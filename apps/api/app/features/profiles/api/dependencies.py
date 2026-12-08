from typing import Annotated, cast

from fastapi import Depends, Request

from ....core.config import BrowserSettings
from ...browser.runtime.launcher import BrowserLauncher
from ..repositories.profiles import ProfileRepository
from ..services.profiles import ProfileService


def get_profiles(request: Request) -> ProfileService:
    """Build the profile service around the shared repository."""
    repository = cast(ProfileRepository, request.app.state.profile_repository)
    launcher = cast(BrowserLauncher, request.app.state.browser_launcher)
    settings = cast(BrowserSettings, request.app.state.browser_settings)
    return ProfileService(repository, launcher, settings)


ProfilesDep = Annotated[ProfileService, Depends(get_profiles)]
