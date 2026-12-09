from uuid import UUID

from fastapi import APIRouter, Response

from ....shared.schemas import ErrorResponse
from ..helpers.check import ProxyCheck
from ..model import ProxyConfig
from .dependencies import ProxiesDep
from .schemas import CreateProxy, ProxyResponse, UpdateProxy

router = APIRouter(prefix="/proxies", tags=["proxies"])


@router.get("")
def list_proxies(proxies: ProxiesDep) -> list[ProxyResponse]:
    """List saved proxy profiles."""
    return [
        ProxyResponse.from_record(proxy) for proxy in proxies.list_proxies()
    ]


@router.post("", status_code=201, responses={409: {"model": ErrorResponse}})
def create_proxy(data: CreateProxy, proxies: ProxiesDep) -> ProxyResponse:
    """Create a reusable proxy with validated connection fields."""
    config = ProxyConfig.model_validate(data.model_dump(exclude={"name"}))
    return ProxyResponse.from_record(proxies.create(data.name, config))


@router.get("/{proxy_id}", responses={404: {"model": ErrorResponse}})
def get_proxy(proxy_id: UUID, proxies: ProxiesDep) -> ProxyResponse:
    """Return one proxy without its password."""
    return ProxyResponse.from_record(proxies.get(proxy_id))


@router.post("/{proxy_id}/check", responses={404: {"model": ErrorResponse}})
async def check_proxy(
    proxy_id: UUID, proxies: ProxiesDep, response: Response
) -> ProxyCheck:
    """Return the exit IP, connection timing and available GeoIP data."""
    response.headers["Cache-Control"] = "no-store"
    return await proxies.check(proxy_id)


@router.patch(
    "/{proxy_id}",
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def update_proxy(
    proxy_id: UUID, data: UpdateProxy, proxies: ProxiesDep
) -> ProxyResponse:
    """Apply the supplied changes to an existing proxy."""
    return ProxyResponse.from_record(
        proxies.update(proxy_id, data.model_dump(exclude_unset=True))
    )


@router.delete(
    "/{proxy_id}",
    status_code=204,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def delete_proxy(proxy_id: UUID, proxies: ProxiesDep) -> Response:
    """Delete an unassigned proxy profile."""
    proxies.delete(proxy_id)
    return Response(status_code=204)
