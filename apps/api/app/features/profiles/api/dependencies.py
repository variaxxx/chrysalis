from typing import Annotated, cast

from fastapi import Depends, Request

from ....core.config import BrowserSettings
from ....shared.profile_locks import ProfileLocks
from ..repositories.profiles import ProfileRepository
from ..services.profiles import ProfileService


def get_profiles(request: Request) -> ProfileService:
    """Build the profile service around the shared repository."""
    repository = cast(ProfileRepository, request.app.state.profile_repository)
    profile_locks = cast(ProfileLocks, request.app.state.profile_locks)
    settings = cast(BrowserSettings, request.app.state.browser_settings)
    return ProfileService(repository, profile_locks, settings)


ProfilesDep = Annotated[ProfileService, Depends(get_profiles)]
