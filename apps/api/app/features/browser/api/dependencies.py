from typing import Annotated, cast

from fastapi import Depends, Request
from starlette.requests import HTTPConnection

from ....shared.profile_locks import ProfileLocks
from ...profiles.api.dependencies import ProfilesDep
from ...proxies.api.dependencies import ProxiesDep
from ..repositories.sessions import BrowserSessionRepository
from ..runtime.launcher import BrowserLauncher
from ..services.browser import BrowserService


async def get_browser_launcher(connection: HTTPConnection) -> BrowserLauncher:
    """Resolve the launcher for either an HTTP or a WebSocket request."""
    return cast(BrowserLauncher, connection.app.state.browser_launcher)


LauncherDep = Annotated[BrowserLauncher, Depends(get_browser_launcher)]


def get_browser(
    request: Request,
    profiles: ProfilesDep,
    proxies: ProxiesDep,
    launcher: LauncherDep,
) -> BrowserService:
    """Build the browser service using the shared process manager."""
    sessions = cast(
        BrowserSessionRepository, request.app.state.browser_sessions
    )
    profile_locks = cast(ProfileLocks, request.app.state.profile_locks)
    return BrowserService(profiles, proxies, sessions, launcher, profile_locks)


BrowserDep = Annotated[BrowserService, Depends(get_browser)]
