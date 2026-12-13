"""Relay binary RFB data for local TigerVNC sessions."""

import asyncio
from contextlib import suppress
from time import time
from urllib.parse import urlsplit
from uuid import UUID

from dishka.integrations.fastapi import FromDishka, inject_sync
from fastapi import APIRouter, WebSocket
from starlette.requests import HTTPConnection
from starlette.websockets import WebSocketDisconnect

from ...auth.service import AuthService, Login
from ..runtime.launcher import BrowserLauncher

router = APIRouter(prefix="/browser/sessions", tags=["browser"])


def is_loopback_host(connection: HTTPConnection) -> bool:
    """Accept only unambiguous loopback Host headers."""
    hosts = connection.headers.getlist("host")
    return len(hosts) == 1 and is_loopback_authority(hosts[0])


def is_loopback_authority(value: str) -> bool:
    """Validate a loopback address with an optional port."""
    try:
        host = urlsplit(f"//{value}")
        if host.hostname not in {"localhost", "127.0.0.1", "::1"}:
            return False
        authority = "[::1]" if host.hostname == "::1" else host.hostname
        if host.port is not None:
            authority += f":{host.port}"
        return value.lower() == authority
    except ValueError:
        return False


def _allows_viewer(websocket: WebSocket) -> bool:
    """Check the exact public host and origin or the local viewer allowlist."""
    origins = websocket.headers.getlist("origin")
    public_origin = websocket.app.state.public_origin
    if public_origin and websocket.headers.getlist("host") == [
        public_origin.removeprefix("https://")
    ]:
        return origins == [public_origin]
    if not is_loopback_host(websocket):
        return False
    scheme = "https" if websocket.scope["scheme"] == "wss" else "http"
    expected = f"{scheme}://{websocket.headers['host'].lower()}"
    return len(origins) == 1 and origins[0] in (
        expected,
        *websocket.app.state.ws_origins,
    )


async def _watch_login(auth: AuthService, login: Login) -> int:
    """Close the stream when access expires or the login is revoked."""
    while await asyncio.to_thread(auth.active, login):
        await asyncio.sleep(max(0, min(15, login.deadline - time())))
    return 1008


async def _to_rfb(websocket: WebSocket, writer: asyncio.StreamWriter) -> int:
    """Forward browser input and reject nonbinary frames."""
    while True:
        message = await websocket.receive()
        if message["type"] == "websocket.disconnect":
            return 1000
        data = message.get("bytes")
        if data is None:
            return 1003
        writer.write(data)
        await writer.drain()


async def _from_rfb(websocket: WebSocket, reader: asyncio.StreamReader) -> int:
    """Forward the RFB byte stream in bounded binary frames."""
    while data := await reader.read(65536):
        await websocket.send_bytes(data)
    return 1000


@router.websocket("/{session_id}/stream", name="browser_stream")
@inject_sync
async def browser_stream(
    session_id: UUID,
    websocket: WebSocket,
    launcher: FromDishka[BrowserLauncher],
) -> None:
    """Bridge the viewer to its current session's private Unix socket."""
    if not _allows_viewer(websocket):
        await websocket.close(code=1008)
        return
    prefix = "chrysalis."
    tickets = [
        protocol[len(prefix) :]
        for protocol in websocket.scope["subprotocols"]
        if protocol.startswith(prefix)
    ]
    if len(tickets) != 1 or len(tickets[0]) > 4096:
        await websocket.close(code=1008)
        return
    auth: AuthService = websocket.app.state.auth
    login = await asyncio.to_thread(auth.verify, tickets[0], session_id)
    if login is None:
        await websocket.close(code=1008)
        return
    stream = await asyncio.to_thread(launcher.stream, session_id)
    if stream is None:
        await websocket.close(code=1008)
        return
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_unix_connection(stream.socket), timeout=2
        )
    except (OSError, asyncio.TimeoutError):
        await websocket.close(code=1008)
        return
    try:
        if await asyncio.to_thread(
            launcher.stream, session_id
        ) != stream or not await asyncio.to_thread(auth.active, login):
            await websocket.close(code=1008)
            return
        protocols = websocket.scope["subprotocols"]
        await websocket.accept(
            subprotocol="binary" if "binary" in protocols else None
        )
        tasks = (
            asyncio.create_task(_to_rfb(websocket, writer)),
            asyncio.create_task(_from_rfb(websocket, reader)),
            asyncio.create_task(_watch_login(auth, login)),
        )
        code = 1011
        try:
            done, _ = await asyncio.wait(
                tasks, return_when=asyncio.FIRST_COMPLETED
            )
            code = next(iter(done)).result()
        except (OSError, RuntimeError, WebSocketDisconnect):
            pass
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            with suppress(OSError, RuntimeError, WebSocketDisconnect):
                await websocket.close(code=code)
    finally:
        writer.close()
        with suppress(OSError):
            await writer.wait_closed()
