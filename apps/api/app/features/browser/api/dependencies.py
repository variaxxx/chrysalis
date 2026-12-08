from typing import Annotated, cast

from fastapi import Depends, Request

from ...profiles.api.dependencies import ProfilesDep
from ..runtime.launcher import BrowserLauncher
from ..services.browser import BrowserService


def get_browser(request: Request, profiles: ProfilesDep) -> BrowserService:
    """Build the browser service using the shared process manager."""
    launcher = cast(BrowserLauncher, request.app.state.browser_launcher)
    return BrowserService(profiles, launcher)


BrowserDep = Annotated[BrowserService, Depends(get_browser)]
