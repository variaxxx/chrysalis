from tempfile import NamedTemporaryFile
from typing import Annotated
from uuid import UUID

from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from starlette.concurrency import run_in_threadpool

from ....shared.schemas import ErrorResponse
from ...auth.routes import require_access
from ...auth.service import Login
from ..model import BrowserSession
from ..runtime import sandbox
from ..runtime.launcher import BrowserLauncher
from ..services.browser import BrowserService
from .schemas import (
    BrowserSessionPage,
    BrowserSessionResponse,
    BrowserStatusResponse,
)
from .stream import is_loopback_authority, is_loopback_host

router = APIRouter(
    route_class=DishkaSyncRoute,
    prefix="/profiles/{profile_id}/browser",
    tags=["browser"],
    responses={404: {"model": ErrorResponse}},
)

sessions_router = APIRouter(
    route_class=DishkaSyncRoute,
    prefix="/profiles/{profile_id}/sessions",
    tags=["browser"],
    responses={404: {"model": ErrorResponse}},
)


def _describe(
    session: BrowserSession | None,
    request: Request,
    response: Response,
    launcher: BrowserLauncher,
    login: Login,
) -> BrowserStatusResponse:
    """Expose the current state or the result of a lifecycle request."""
    if session is None:
        return BrowserStatusResponse(status="stopped", session=None)
    stream_url = None
    connection_url = None
    if session.status == "running":
        stream = launcher.stream(session.id)
        if stream is not None:
            url = request.url_for("browser_stream", session_id=session.id)
            stream_url = url.path
            hosts = request.headers.getlist("host")
            internal_host = request.app.state.ws_internal_host
            loopback_host = request.app.state.ws_loopback_host
            public_origin = request.app.state.public_origin
            if internal_host and hosts == [internal_host]:
                if public_origin:
                    url = url.replace(
                        scheme="wss",
                        netloc=public_origin.removeprefix("https://"),
                    )
                elif is_loopback_authority(loopback_host):
                    url = url.replace(netloc=loopback_host)
                else:
                    url = None
            elif not is_loopback_host(request):
                url = None
            if url is not None:
                ticket = request.app.state.auth.stream_ticket(login, session.id)
                connection_url = str(url.replace(fragment=ticket))
                response.headers["Cache-Control"] = "no-store"
    return BrowserStatusResponse(
        status=session.status,
        session=BrowserSessionResponse.model_validate(session),
        stream_url=stream_url,
        connection_url=connection_url,
    )


@router.get("")
def browser_status(
    profile_id: UUID,
    browser: FromDishka[BrowserService],
    request: Request,
    response: Response,
    launcher: FromDishka[BrowserLauncher],
    login: Annotated[Login, Depends(require_access)],
) -> BrowserStatusResponse:
    """Report the current browser session status."""
    return _describe(
        browser.status(profile_id), request, response, launcher, login
    )


@router.post(
    "/start", status_code=202, responses={409: {"model": ErrorResponse}}
)
def start_browser(
    profile_id: UUID,
    browser: FromDishka[BrowserService],
    request: Request,
    response: Response,
    launcher: FromDishka[BrowserLauncher],
    login: Annotated[Login, Depends(require_access)],
) -> BrowserStatusResponse:
    """Request a browser launch for the stored profile."""
    return _describe(
        browser.start(profile_id), request, response, launcher, login
    )


@router.post("/stop")
def stop_browser(
    profile_id: UUID,
    browser: FromDishka[BrowserService],
    request: Request,
    response: Response,
    launcher: FromDishka[BrowserLauncher],
    login: Annotated[Login, Depends(require_access)],
) -> BrowserStatusResponse:
    """Stop the profile's browser process."""
    return _describe(
        browser.stop(profile_id), request, response, launcher, login
    )


@sessions_router.get("")
def list_sessions(
    profile_id: UUID,
    browser: FromDishka[BrowserService],
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0, le=2**63 - 1)] = 0,
) -> BrowserSessionPage:
    """Return a page of launch history for a current or archived profile."""
    items, total = browser.history(profile_id, limit=limit, offset=offset)
    return BrowserSessionPage(
        items=[BrowserSessionResponse.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


_active_uploads: set[UUID] = set()


@router.post("/uploads")
async def upload_file(
    profile_id: UUID,
    session_id: UUID,
    name: str,
    request: Request,
    browser: FromDishka[BrowserService],
    launcher: FromDishka[BrowserLauncher],
    login: Annotated[Login, Depends(require_access)],
) -> dict[str, str]:
    """Publish a complete file only to the connected viewer session."""
    if (
        not name
        or name.startswith(".")
        or len(name.encode()) > 255
        or any(c in "/\\" or not c.isprintable() for c in name)
    ):
        raise HTTPException(400, "Choose a visible file with a valid name.")
    session = await run_in_threadpool(browser.status, profile_id)
    stream = launcher.stream(session_id)
    if not session or session.id != session_id or not stream:
        raise HTTPException(409, "The browser session has ended.")
    if session_id in _active_uploads:
        raise HTTPException(409, "Another upload is in progress.")
    _active_uploads.add(session_id)
    directory = stream.socket.parent / "uploads"
    try:
        files = list(directory.iterdir())
        if len(files) >= 100:
            raise HTTPException(413, "Session limit reached (100 files).")
        remaining = 100 * 1024**2 - sum(f.stat().st_size for f in files)
        target = directory / name
        if target.exists():
            raise HTTPException(
                409, "File already exists. Rename it and retry."
            )
        with NamedTemporaryFile(dir=directory, prefix=".part-") as temp:
            async for chunk in request.stream():
                remaining -= len(chunk)
                if remaining < 0:
                    raise HTTPException(
                        413, "Session limit exceeded (100 MiB)."
                    )
                await run_in_threadpool(temp.write, chunk)
            temp.flush()
            if launcher.stream(session_id) != stream:
                raise HTTPException(409, "The browser session has ended.")
            target.hardlink_to(temp.name)
    except FileNotFoundError as exc:
        raise HTTPException(409, "The browser session has ended.") from exc
    except OSError as exc:
        raise HTTPException(503, "Unable to store the file.") from exc
    finally:
        _active_uploads.discard(session_id)
    return {"directory": "/uploads" if sandbox.enabled() else str(directory)}
