from typing import Annotated, Literal
from uuid import UUID

from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter, Query, Response

from ....shared.schemas import ErrorResponse
from ..helpers.check import ProxyCheck
from ..model import ProxyConfig, ProxyProtocol
from ..services.proxies import ProxyService
from .schemas import CreateProxy, ProxyResponse, UpdateProxy

router = APIRouter(
    route_class=DishkaSyncRoute, prefix="/proxies", tags=["proxies"]
)


@router.get("")
def list_proxies(
    proxies: FromDishka[ProxyService],
    q: Annotated[
        str | None, Query(max_length=256, pattern=r"^[^\x00]*$")
    ] = None,
    protocol: ProxyProtocol | None = None,
    sort: Literal["name", "protocol", "address"] = "name",
    order: Literal["asc", "desc"] = "asc",
) -> list[ProxyResponse]:
    """List saved proxy profiles."""
    return [
        ProxyResponse.from_record(proxy)
        for proxy in proxies.list_proxies(
            q=q, protocol=protocol, sort=sort, order=order
        )
    ]


@router.post("", status_code=201, responses={409: {"model": ErrorResponse}})
def create_proxy(
    data: CreateProxy, proxies: FromDishka[ProxyService]
) -> ProxyResponse:
    """Create a reusable proxy with validated connection fields."""
    config = ProxyConfig.model_validate(data.model_dump(exclude={"name"}))
    return ProxyResponse.from_record(proxies.create(data.name, config))


@router.get("/{proxy_id}", responses={404: {"model": ErrorResponse}})
def get_proxy(
    proxy_id: UUID, proxies: FromDishka[ProxyService]
) -> ProxyResponse:
    """Return one proxy without its password."""
    return ProxyResponse.from_record(proxies.get(proxy_id))


@router.post("/{proxy_id}/check", responses={404: {"model": ErrorResponse}})
async def check_proxy(
    proxy_id: UUID, proxies: FromDishka[ProxyService], response: Response
) -> ProxyCheck:
    """Return the exit IP, connection timing and available GeoIP data."""
    response.headers["Cache-Control"] = "no-store"
    return await proxies.check(proxy_id)


@router.patch(
    "/{proxy_id}",
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def update_proxy(
    proxy_id: UUID, data: UpdateProxy, proxies: FromDishka[ProxyService]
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
def delete_proxy(proxy_id: UUID, proxies: FromDishka[ProxyService]) -> Response:
    """Delete an unassigned proxy profile."""
    proxies.delete(proxy_id)
    return Response(status_code=204)
