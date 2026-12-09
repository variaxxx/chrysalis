from uuid import UUID

from starlette.concurrency import run_in_threadpool

from ..helpers.check import ProxyCheck, check_proxy
from ..model import ProxyConfig
from ..repositories.models import ProxyRecord
from ..repositories.proxies import ProxyRepository


class ProxyService:
    """Manage proxy profiles shared by browser profiles."""

    def __init__(self, repository: ProxyRepository) -> None:
        """Use the application proxy repository."""
        self._repository = repository

    def list_proxies(self) -> list[ProxyRecord]:
        """List configured proxies."""
        return self._repository.list_proxies()

    def get(self, proxy_id: UUID) -> ProxyRecord:
        """Get a proxy by ID."""
        return self._repository.get(proxy_id)

    def create(self, name: str, config: ProxyConfig) -> ProxyRecord:
        """Save a validated proxy configuration."""
        return self._repository.add(name, config)

    def update(self, proxy_id: UUID, changes: dict) -> ProxyRecord:
        """Apply a partial update to a proxy."""
        return self._repository.update(proxy_id, changes)

    def delete(self, proxy_id: UUID) -> None:
        """Delete an unassigned proxy."""
        self._repository.delete(proxy_id)

    async def check(self, proxy_id: UUID) -> ProxyCheck:
        """Check reachability and geography using the stored settings."""
        record = await run_in_threadpool(self.get, proxy_id)
        return await check_proxy(record.to_config())
