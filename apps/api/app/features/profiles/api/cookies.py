from time import time
from typing import Annotated, Literal
from uuid import UUID

from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, ValidationError
from starlette.concurrency import run_in_threadpool

from ....shared.schemas import ErrorResponse
from ..services.profiles import ProfileService

router = APIRouter(
    route_class=DishkaSyncRoute,
    prefix="/{profile_id}/cookies",
    responses={
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
)
MAX_COOKIE_PAYLOAD = 16 * 1024**2


class CookieEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    name: str
    value: str
    domain: str = Field(min_length=1, max_length=255)
    path: str = Field(pattern=r"^/")
    expires: FiniteFloat
    httpOnly: bool
    secure: bool
    sameSite: Literal["Strict", "Lax", "None"]
    partitionKey: str | None = None


class CookieBundle(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    cookies: list[CookieEntry] = Field(max_length=10_000)


class CookieImportResult(BaseModel):
    imported: int


@router.get("", response_model_exclude_none=True)
def download_cookies(
    profile_id: UUID,
    profiles: FromDishka[ProfileService],
    response: Response,
    domain: Annotated[list[str] | None, Query()] = None,
) -> CookieBundle:
    """Download persistent cookies for a stopped profile."""
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Disposition"] = (
        f'attachment; filename="cookies-{profile_id}.json"'
    )
    cookies = profiles.export_cookies(profile_id, domain or [])
    return CookieBundle.model_validate({"cookies": cookies})


@router.post(
    "",
    responses={
        413: {"model": ErrorResponse},
        415: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": {"$ref": "#/components/schemas/CookieBundle"}
                }
            },
        }
    },
)
async def upload_cookies(
    profile_id: UUID, request: Request, profiles: FromDishka[ProfileService]
) -> CookieImportResult:
    """Merge unexpired persistent cookies into a stopped profile."""
    content_type = request.headers.get("content-type", "").split(";", 1)[0]
    if content_type.strip().lower() != "application/json":
        raise HTTPException(415, "Send the cookie bundle as application/json")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_COOKIE_PAYLOAD:
            raise HTTPException(413, "Cookie bundle exceeds 16 MiB")
        body.extend(chunk)
    try:
        bundle = CookieBundle.model_validate_json(body)
    except ValidationError:
        raise HTTPException(422, "Invalid cookie bundle") from None
    now = time()
    if any(cookie.expires <= now for cookie in bundle.cookies):
        raise HTTPException(
            422, "Only unexpired persistent cookies can be imported"
        )
    await run_in_threadpool(
        profiles.import_cookies,
        profile_id,
        [cookie.model_dump(exclude_none=True) for cookie in bundle.cookies],
    )
    return CookieImportResult(imported=len(bundle.cookies))
