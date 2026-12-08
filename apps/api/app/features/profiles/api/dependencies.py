from typing import Annotated, cast

from fastapi import Depends, Request

from ...browser.runtime.launcher import BrowserLauncher
from ..repositories.profiles import ProfileRepository
from ..services.profiles import ProfileService


def get_profiles(request: Request) -> ProfileService:
    """Build the profile service around the shared repository."""
    repository = cast(ProfileRepository, request.app.state.profile_repository)
    launcher = cast(BrowserLauncher, request.app.state.browser_launcher)
    return ProfileService(repository, launcher)


ProfilesDep = Annotated[ProfileService, Depends(get_profiles)]
