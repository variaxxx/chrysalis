from typing import Annotated, cast

from fastapi import Depends, Request

from ..repositories.profiles import ProfileRepository
from ..services.profiles import ProfileService


def get_profiles(request: Request) -> ProfileService:
    """Build the profile service around the shared repository."""
    repository = cast(ProfileRepository, request.app.state.profile_repository)
    return ProfileService(repository)


ProfilesDep = Annotated[ProfileService, Depends(get_profiles)]
