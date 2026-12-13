from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ...browser.helpers.cookies import CookieStoreError
from ..errors import (
    ArchiveStorageFull,
    InvalidProfileArchive,
    ProfileAlreadyExists,
    ProfileCleanupError,
    ProfileInUse,
    ProfileNotFound,
)


async def profile_not_found(
    _request: Request, error: ProfileNotFound
) -> JSONResponse:
    """Return the HTTP response for a missing profile."""
    return JSONResponse({"detail": str(error)}, status_code=404)


async def profile_conflict(
    _request: Request, error: ProfileAlreadyExists | ProfileInUse
) -> JSONResponse:
    """Return the HTTP response for a profile conflict."""
    return JSONResponse({"detail": str(error)}, status_code=409)


async def invalid_archive(
    _request: Request, error: InvalidProfileArchive
) -> JSONResponse:
    """Return a validation error for an invalid profile ZIP."""
    return JSONResponse({"detail": str(error)}, status_code=400)


async def cookie_store_error(
    _request: Request, error: CookieStoreError
) -> JSONResponse:
    """Report a browser cookie error without returning cookie values."""
    return JSONResponse({"detail": str(error)}, status_code=502)


async def archive_storage_full(
    _request: Request, error: ArchiveStorageFull
) -> JSONResponse:
    """Report that the archive needs more disk space."""
    return JSONResponse({"detail": str(error)}, status_code=507)


async def profile_cleanup_error(
    _request: Request, error: ProfileCleanupError
) -> JSONResponse:
    """Return a retryable cleanup error without exposing storage paths."""
    return JSONResponse({"detail": str(error)}, status_code=500)


def register_profile_errors(app: FastAPI) -> None:
    """Register HTTP responses for profile errors."""
    app.add_exception_handler(ProfileNotFound, profile_not_found)
    app.add_exception_handler(ProfileAlreadyExists, profile_conflict)
    app.add_exception_handler(ProfileInUse, profile_conflict)
    app.add_exception_handler(InvalidProfileArchive, invalid_archive)
    app.add_exception_handler(CookieStoreError, cookie_store_error)
    app.add_exception_handler(ArchiveStorageFull, archive_storage_full)
    app.add_exception_handler(ProfileCleanupError, profile_cleanup_error)
