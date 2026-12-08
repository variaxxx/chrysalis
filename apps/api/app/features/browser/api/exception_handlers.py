from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ..errors import UnsupportedBrowserEngine


async def unsupported_engine(
    _request: Request, error: UnsupportedBrowserEngine
) -> JSONResponse:
    """Return the HTTP response for an unsupported browser engine."""
    return JSONResponse({"detail": str(error)}, status_code=409)


def register_browser_errors(app: FastAPI) -> None:
    """Register HTTP responses for browser errors."""
    app.add_exception_handler(UnsupportedBrowserEngine, unsupported_engine)
