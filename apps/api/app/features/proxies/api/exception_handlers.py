from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ..errors import InvalidProxyConfiguration, ProxyConflict, ProxyNotFound


async def proxy_not_found(
    _request: Request, error: ProxyNotFound
) -> JSONResponse:
    """Return a response for an unknown proxy."""
    return JSONResponse({"detail": str(error)}, status_code=404)


async def proxy_conflict(
    _request: Request, error: ProxyConflict
) -> JSONResponse:
    """Return the reason a proxy operation is blocked."""
    return JSONResponse({"detail": str(error)}, status_code=409)


async def invalid_proxy(
    _request: Request, error: InvalidProxyConfiguration
) -> JSONResponse:
    """Return a validation response without echoing credentials."""
    return JSONResponse({"detail": str(error)}, status_code=400)


def register_proxy_errors(app: FastAPI) -> None:
    """Register HTTP mappings for proxy errors."""
    app.add_exception_handler(ProxyNotFound, proxy_not_found)
    app.add_exception_handler(ProxyConflict, proxy_conflict)
    app.add_exception_handler(InvalidProxyConfiguration, invalid_proxy)
