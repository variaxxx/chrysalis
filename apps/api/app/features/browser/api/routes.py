from uuid import UUID

from fastapi import APIRouter

from ....shared.schemas import ErrorResponse
from .dependencies import BrowserDep
from .schemas import BrowserStatusResponse

router = APIRouter(
    prefix="/profiles/{profile_id}/browser",
    tags=["browser"],
    responses={404: {"model": ErrorResponse}},
)


@router.get("")
def browser_status(
    profile_id: UUID, browser: BrowserDep
) -> BrowserStatusResponse:
    """Report the current browser session status."""
    return BrowserStatusResponse(status=browser.status(profile_id))


@router.post(
    "/start", status_code=202, responses={409: {"model": ErrorResponse}}
)
def start_browser(
    profile_id: UUID, browser: BrowserDep
) -> BrowserStatusResponse:
    """Request a browser launch for the stored profile."""
    return BrowserStatusResponse(status=browser.start(profile_id))


@router.post("/stop")
def stop_browser(
    profile_id: UUID, browser: BrowserDep
) -> BrowserStatusResponse:
    """Stop the profile's browser process."""
    return BrowserStatusResponse(status=browser.stop(profile_id))
