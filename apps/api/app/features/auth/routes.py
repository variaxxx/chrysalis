from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from .service import AuthService, Login


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=1024)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(pattern=r"^[A-Za-z0-9_-]{43}$")


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"]
    expires_in: int


class AuthRoute(APIRoute):
    """Keep submitted secrets out of validation responses."""

    def get_route_handler(self):
        """Wrap auth endpoints with redacted input errors."""
        original = super().get_route_handler()

        async def handler(request: Request) -> Response:
            """Return a generic, non-cacheable validation error."""
            try:
                return await original(request)
            except RequestValidationError:
                raise HTTPException(
                    422,
                    "Invalid authentication request",
                    headers={"Cache-Control": "no-store"},
                ) from None

        return handler


router = APIRouter(prefix="/auth", tags=["auth"], route_class=AuthRoute)
bearer = HTTPBearer(auto_error=False)


def get_auth(request: Request) -> AuthService:
    """Return the shared authentication service."""
    return request.app.state.auth


def require_access(
    token: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    auth: Annotated[AuthService, Depends(get_auth)],
) -> Login:
    """Require a valid Bearer credential for protected HTTP routes."""
    login = (
        auth.verify(token.credentials)
        if token and len(token.credentials) <= 4096
        else None
    )
    if login is None:
        raise HTTPException(
            401, "Invalid access token", headers={"WWW-Authenticate": "Bearer"}
        )
    return login


@router.post("/login", response_model=TokenPair)
def login(
    body: Credentials,
    request: Request,
    response: Response,
    auth: Annotated[AuthService, Depends(get_auth)],
):
    """Exchange administrator credentials for a token pair."""
    source = auth.login_source(
        request.client.host if request.client else "local",
        request.headers.getlist("x-chrysalis-client-ip"),
    )
    if not auth.password_checks.acquire(blocking=False):
        raise HTTPException(503, "Login is busy", headers={"Retry-After": "1"})
    try:
        if not auth.allow_attempt(source):
            raise HTTPException(
                429, "Too many login attempts", headers={"Retry-After": "60"}
            )
        pair = auth.sign_in(body.username, body.password)
    finally:
        auth.password_checks.release()
    if pair is None:
        raise HTTPException(401, "Invalid credentials")
    response.headers["Cache-Control"] = "no-store"
    return pair


@router.get("/session", status_code=204)
def session(_login: Annotated[Login, Depends(require_access)]) -> Response:
    """Confirm that the access token belongs to an active login."""
    return Response(status_code=204, headers={"Cache-Control": "no-store"})


@router.post("/refresh", response_model=TokenPair)
def refresh(
    body: RefreshRequest,
    response: Response,
    auth: Annotated[AuthService, Depends(get_auth)],
):
    """Exchange the current refresh token for a new pair."""
    pair = auth.refresh(body.refresh_token)
    if pair is None:
        raise HTTPException(401, "Invalid refresh token")
    response.headers["Cache-Control"] = "no-store"
    return pair


@router.post("/logout", status_code=204)
def logout(
    body: RefreshRequest, auth: Annotated[AuthService, Depends(get_auth)]
) -> Response:
    """Revoke the current login."""
    auth.logout(body.refresh_token)
    return Response(status_code=204, headers={"Cache-Control": "no-store"})
