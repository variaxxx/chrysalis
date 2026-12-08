from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ..errors import ProfileAlreadyExists, ProfileNotFound


async def profile_not_found(
    _request: Request, error: ProfileNotFound
) -> JSONResponse:
    """Return the HTTP response for a missing profile."""
    return JSONResponse({"detail": str(error)}, status_code=404)


async def duplicate_profile(
    _request: Request, error: ProfileAlreadyExists
) -> JSONResponse:
    """Return the HTTP response for a profile conflict."""
    return JSONResponse({"detail": str(error)}, status_code=409)


def register_profile_errors(app: FastAPI) -> None:
    """Register HTTP responses for profile errors."""
    app.add_exception_handler(ProfileNotFound, profile_not_found)
    app.add_exception_handler(ProfileAlreadyExists, duplicate_profile)
