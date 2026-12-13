from tempfile import SpooledTemporaryFile
from typing import Annotated, Literal, cast
from urllib.parse import quote
from uuid import UUID

from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter, HTTPException, Query, Request, Response
from fastapi.responses import StreamingResponse
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool

from ....shared.schemas import ErrorResponse
from ..helpers.import_archive import MAX_ARCHIVE_BYTES
from ..model import Profile, ProfileChanges
from ..services.profiles import ProfileService
from .cookies import router as cookies_router
from .schemas import (
    CreateProfile,
    FingerprintResponse,
    ProfilePage,
    ProfileResponse,
    ProfileTags,
    UpdateProfile,
)

router = APIRouter(
    route_class=DishkaSyncRoute, prefix="/profiles", tags=["profiles"]
)
router.include_router(cookies_router)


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
    profiles: FromDishka[ProfileService],
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0, le=2**63 - 1)] = 0,
    q: Annotated[
        str | None, Query(max_length=256, pattern=r"^[^\x00]*$")
    ] = None,
    os_type: Literal["windows", "macos", "linux"] | None = None,
    tag: Annotated[
        str | None, Query(max_length=64, pattern=r"^[^\x00]*$")
    ] = None,
    proxy_id: UUID | None = None,
    sort: Literal["created_at", "name", "last_launched_at"] = "created_at",
    order: Literal["asc", "desc"] = "asc",
) -> ProfilePage:
    """Return one filtered and sorted page of browser profiles."""
    items, total = profiles.list_profiles(
        limit=limit,
        offset=offset,
        q=q,
        os_type=os_type,
        tag=tag,
        proxy_id=proxy_id,
        sort=sort,
        order=order,
    )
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
    data: CreateProfile, profiles: FromDishka[ProfileService]
) -> ProfileResponse:
    """Create an independent browser profile."""
    return describe(profiles.create(Profile(**data.model_dump())))


@router.post(
    "/import",
    status_code=201,
    responses={
        400: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
        415: {"model": ErrorResponse},
    },
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/zip": {
                    "schema": {"type": "string", "format": "binary"}
                }
            },
        }
    },
)
async def import_profile(
    request: Request,
    profiles: FromDishka[ProfileService],
    name: Annotated[str | None, Query(max_length=64)] = None,
) -> ProfileResponse:
    """Create a profile from the ZIP returned by the export endpoint."""
    content_type = request.headers.get("content-type", "").split(";", 1)[0]
    if content_type.strip().lower() not in {
        "application/zip",
        "application/octet-stream",
    }:
        raise HTTPException(415, "Send the ZIP archive as the request body")
    with (
        profiles.archive_storage() as archive_dir,
        SpooledTemporaryFile(
            max_size=4 * 1024**2, mode="w+b", dir=archive_dir
        ) as archive,
    ):
        size = 0
        async for chunk in request.stream():
            size += len(chunk)
            if size > MAX_ARCHIVE_BYTES:
                raise HTTPException(413, "Profile archive exceeds 2 GiB")
            await run_in_threadpool(archive.write, chunk)
        await run_in_threadpool(archive.seek, 0)
        profile = await run_in_threadpool(
            profiles.import_archive, archive, name
        )
    return describe(profile)


@router.get("/tags")
def list_tags(profiles: FromDishka[ProfileService]) -> ProfileTags:
    """List the tags available for profile assignment."""
    return ProfileTags(tags=profiles.list_tags())


@router.get("/{profile_id}", responses={404: {"model": ErrorResponse}})
def get_profile(
    profile_id: UUID, profiles: FromDishka[ProfileService]
) -> ProfileResponse:
    """Return one profile by its ID."""
    return describe(profiles.get(profile_id))


@router.get(
    "/{profile_id}/export",
    response_class=StreamingResponse,
    responses={
        200: {
            "content": {
                "application/zip": {
                    "schema": {"type": "string", "format": "binary"}
                }
            }
        },
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
    },
)
def export_profile(
    profile_id: UUID, profiles: FromDishka[ProfileService]
) -> StreamingResponse:
    """Download a ZIP snapshot of a stopped browser profile."""
    archive = profiles.export(profile_id)
    filename = quote(archive.filename, safe="")
    return StreamingResponse(
        archive.chunks(),
        media_type="application/zip",
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": f"attachment; filename*=UTF-8''{filename}",
            "Content-Length": str(archive.size),
        },
        background=BackgroundTask(archive.stream.close),
    )


@router.get(
    "/{profile_id}/fingerprint", responses={404: {"model": ErrorResponse}}
)
def get_fingerprint(
    profile_id: UUID, profiles: FromDishka[ProfileService]
) -> FingerprintResponse:
    """Return the fingerprint summary saved for this profile."""
    return FingerprintResponse(fingerprint=profiles.fingerprint(profile_id))


@router.delete(
    "/{profile_id}/fingerprint",
    status_code=204,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def reset_fingerprint(
    profile_id: UUID, profiles: FromDishka[ProfileService]
) -> Response:
    """Generate a fresh fingerprint on the next launch."""
    profiles.reset_fingerprint(profile_id)
    return Response(status_code=204)


@router.patch(
    "/{profile_id}",
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def update_profile(
    profile_id: UUID, data: UpdateProfile, profiles: FromDishka[ProfileService]
) -> ProfileResponse:
    """Update the provided profile fields, including its tags."""
    changes = cast(ProfileChanges, data.model_dump(exclude_unset=True))
    return describe(profiles.update(profile_id, changes))


@router.delete(
    "/{profile_id}",
    status_code=204,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def delete_profile(
    profile_id: UUID, profiles: FromDishka[ProfileService]
) -> Response:
    """Delete a profile after its browser has stopped."""
    profiles.delete(profile_id)
    return Response(status_code=204)
