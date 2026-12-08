from uuid import UUID

from fastapi import APIRouter

from ....shared.schemas import ErrorResponse
from ..model import Profile
from .dependencies import ProfilesDep
from .schemas import CreateProfile, ProfileResponse, ProfileTags

router = APIRouter(prefix="/profiles", tags=["profiles"])


def describe(profile: Profile) -> ProfileResponse:
    """Describe a profile without returning proxy credentials."""
    return ProfileResponse(
        id=profile.id,
        name=profile.name,
        os_type=profile.os_type,
        timezone=profile.timezone,
        locale=profile.locale,
        engine=profile.engine,
        has_proxy=bool(profile.proxy),
        tags=profile.tags,
        last_launched_at=profile.last_launched_at,
    )


@router.get("")
def list_profiles(profiles: ProfilesDep) -> list[ProfileResponse]:
    """List stored browser profiles."""
    return [describe(profile) for profile in profiles.list_profiles()]


@router.post("", status_code=201, responses={409: {"model": ErrorResponse}})
def create_profile(
    data: CreateProfile, profiles: ProfilesDep
) -> ProfileResponse:
    """Create an independent browser profile."""
    return describe(profiles.create(Profile(**data.model_dump())))


@router.get("/tags")
def list_tags(profiles: ProfilesDep) -> ProfileTags:
    """List the tags available for profile assignment."""
    return ProfileTags(tags=profiles.list_tags())


@router.put("/{profile_id}/tags", responses={404: {"model": ErrorResponse}})
def replace_tags(
    profile_id: UUID, data: ProfileTags, profiles: ProfilesDep
) -> ProfileResponse:
    """Replace the profile's tag selection."""
    return describe(profiles.replace_tags(profile_id, data.tags))
