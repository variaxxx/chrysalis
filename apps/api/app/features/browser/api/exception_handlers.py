from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ..errors import BrowserSessionLimit, UnsupportedBrowserEngine


async def browser_conflict(
    _request: Request, error: BrowserSessionLimit | UnsupportedBrowserEngine
) -> JSONResponse:
    """Return the HTTP response for a launch conflict."""
    return JSONResponse({"detail": str(error)}, status_code=409)


def register_browser_errors(app: FastAPI) -> None:
    """Register HTTP responses for browser errors."""
    app.add_exception_handler(UnsupportedBrowserEngine, browser_conflict)
    app.add_exception_handler(BrowserSessionLimit, browser_conflict)
