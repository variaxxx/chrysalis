from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Query, Response

from ....shared.schemas import ErrorResponse
from ..model import Profile, ProfileChanges
from .dependencies import ProfilesDep
from .schemas import (
    CreateProfile,
    FingerprintResponse,
    ProfilePage,
    ProfileResponse,
    ProfileTags,
    UpdateProfile,
)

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
        proxy_id=profile.proxy_id,
        has_proxy=profile.proxy_id is not None,
        tags=profile.tags,
        last_launched_at=profile.last_launched_at,
        browser_status=profile.browser_status,
        current_session_id=profile.current_session_id,
    )


@router.get("")
def list_profiles(
    profiles: ProfilesDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0, le=2**63 - 1)] = 0,
) -> ProfilePage:
    """Return one page of browser profiles in creation order."""
    items, total = profiles.list_profiles(limit=limit, offset=offset)
    return ProfilePage(
        items=[describe(profile) for profile in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    status_code=201,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def create_profile(
    data: CreateProfile, profiles: ProfilesDep
) -> ProfileResponse:
    """Create an independent browser profile."""
    return describe(profiles.create(Profile(**data.model_dump())))


@router.get("/tags")
def list_tags(profiles: ProfilesDep) -> ProfileTags:
    """List the tags available for profile assignment."""
    return ProfileTags(tags=profiles.list_tags())


@router.get("/{profile_id}", responses={404: {"model": ErrorResponse}})
def get_profile(profile_id: UUID, profiles: ProfilesDep) -> ProfileResponse:
    """Return one profile by its ID."""
    return describe(profiles.get(profile_id))


@router.get(
    "/{profile_id}/fingerprint", responses={404: {"model": ErrorResponse}}
)
def get_fingerprint(
    profile_id: UUID, profiles: ProfilesDep
) -> FingerprintResponse:
    """Return the fingerprint summary saved for this profile."""
    return FingerprintResponse(fingerprint=profiles.fingerprint(profile_id))


@router.delete(
    "/{profile_id}/fingerprint",
    status_code=204,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def reset_fingerprint(profile_id: UUID, profiles: ProfilesDep) -> Response:
    """Generate a fresh fingerprint on the next launch."""
    profiles.reset_fingerprint(profile_id)
    return Response(status_code=204)


@router.patch(
    "/{profile_id}",
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def update_profile(
    profile_id: UUID, data: UpdateProfile, profiles: ProfilesDep
) -> ProfileResponse:
    """Update the provided profile fields, including its tags."""
    changes = cast(ProfileChanges, data.model_dump(exclude_unset=True))
    return describe(profiles.update(profile_id, changes))


@router.delete(
    "/{profile_id}",
    status_code=204,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def delete_profile(profile_id: UUID, profiles: ProfilesDep) -> Response:
    """Delete a profile after its browser has stopped."""
    profiles.delete(profile_id)
    return Response(status_code=204)
