from fastapi import APIRouter

from ....shared.schemas import ErrorResponse
from ..model import Profile
from .dependencies import ProfilesDep
from .schemas import CreateProfile, ProfileResponse

router = APIRouter(prefix="/profiles", tags=["profiles"])


def describe(profile: Profile) -> ProfileResponse:
    """Describe a profile without returning proxy credentials."""
    return ProfileResponse(
        name=profile.name,
        os_type=profile.os_type,
        timezone=profile.timezone,
        locale=profile.locale,
        engine=profile.engine,
        has_proxy=bool(profile.proxy),
    )


@router.get("")
def list_profiles(profiles: ProfilesDep) -> list[ProfileResponse]:
    """List stored browser profiles."""
    return [describe(profile) for profile in profiles.list()]


@router.post("", status_code=201, responses={409: {"model": ErrorResponse}})
def create_profile(
    data: CreateProfile, profiles: ProfilesDep
) -> ProfileResponse:
    """Create an independent browser profile."""
    return describe(profiles.create(Profile(**data.model_dump())))
