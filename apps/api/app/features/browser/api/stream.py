"""Relay binary RFB data for local TigerVNC sessions."""

import asyncio
from contextlib import suppress
from hmac import compare_digest
from urllib.parse import urlsplit
from uuid import UUID

from dishka.integrations.fastapi import FromDishka, inject_sync
from fastapi import APIRouter, WebSocket
from starlette.requests import HTTPConnection
from starlette.websockets import WebSocketDisconnect

from ..runtime.launcher import BrowserLauncher

router = APIRouter(prefix="/browser/sessions", tags=["browser"])


def is_loopback_host(connection: HTTPConnection) -> bool:
    """Accept only unambiguous loopback Host headers."""
    hosts = connection.headers.getlist("host")
    return len(hosts) == 1 and _is_loopback_authority(hosts[0])


def _is_loopback_authority(value: str) -> bool:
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


def _allows_origin(websocket: WebSocket, token: str) -> bool:
    """Require a session token when the UI uses a different local origin."""
    scheme = "https" if websocket.scope["scheme"] == "wss" else "http"
    expected = f"{scheme}://{websocket.headers['host'].lower()}"
    origins = websocket.headers.getlist("origin")
    if origins == [expected]:
        return True
    if len(origins) != 1:
        return False
    scheme, _, authority = origins[0].partition("://")
    if scheme not in {"http", "https"} or not _is_loopback_authority(authority):
        return False
    protocol = f"chrysalis.{token}".encode("ascii")
    return any(
        compare_digest(candidate.encode("utf-8"), protocol)
        for candidate in websocket.scope["subprotocols"]
    )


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
    stream = None
    if is_loopback_host(websocket):
        stream = await asyncio.to_thread(launcher.stream, session_id)
    if stream is None or not _allows_origin(websocket, stream.token):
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
        if await asyncio.to_thread(launcher.stream, session_id) != stream:
            await websocket.close(code=1008)
            return
        protocols = websocket.scope["subprotocols"]
        await websocket.accept(
            subprotocol="binary" if "binary" in protocols else None
        )
        tasks = (
            asyncio.create_task(_to_rfb(websocket, writer)),
            asyncio.create_task(_from_rfb(websocket, reader)),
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
