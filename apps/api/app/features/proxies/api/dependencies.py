from typing import Annotated, cast

from fastapi import Depends, Request

from ..repositories.proxies import ProxyRepository
from ..services.proxies import ProxyService


def get_proxies(request: Request) -> ProxyService:
    """Build the service around the shared proxy repository."""
    return ProxyService(
        cast(ProxyRepository, request.app.state.proxy_repository)
    )


ProxiesDep = Annotated[ProxyService, Depends(get_proxies)]
