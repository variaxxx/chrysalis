from typing import Annotated, cast

from fastapi import Depends, Request

from ...profiles.api.dependencies import ProfilesDep
from ...proxies.api.dependencies import ProxiesDep
from ..repositories.sessions import BrowserSessionRepository
from ..runtime.launcher import BrowserLauncher
from ..services.browser import BrowserService


def get_browser(
    request: Request, profiles: ProfilesDep, proxies: ProxiesDep
) -> BrowserService:
    """Build the browser service using the shared process manager."""
    launcher = cast(BrowserLauncher, request.app.state.browser_launcher)
    sessions = cast(
        BrowserSessionRepository, request.app.state.browser_sessions
    )
    return BrowserService(profiles, proxies, sessions, launcher)


BrowserDep = Annotated[BrowserService, Depends(get_browser)]
