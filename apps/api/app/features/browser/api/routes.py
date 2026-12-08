from fastapi import APIRouter

from ....shared.schemas import ErrorResponse
from .dependencies import BrowserDep
from .schemas import BrowserStatusResponse

router = APIRouter(
    prefix="/profiles/{name}/browser",
    tags=["browser"],
    responses={404: {"model": ErrorResponse}},
)


@router.get("")
def browser_status(name: str, browser: BrowserDep) -> BrowserStatusResponse:
    """Report the current browser session status."""
    return BrowserStatusResponse(status=browser.status(name))


@router.post(
    "/start", status_code=202, responses={409: {"model": ErrorResponse}}
)
def start_browser(name: str, browser: BrowserDep) -> BrowserStatusResponse:
    """Request a browser launch for the stored profile."""
    return BrowserStatusResponse(status=browser.start(name))


@router.post("/stop")
def stop_browser(name: str, browser: BrowserDep) -> BrowserStatusResponse:
    """Stop the profile's browser process."""
    return BrowserStatusResponse(status=browser.stop(name))
