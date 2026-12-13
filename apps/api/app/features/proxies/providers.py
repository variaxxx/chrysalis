from dishka import Provider, Scope, provide

from .repositories.proxies import ProxyRepository
from .services.proxies import ProxyService


class ProxiesProvider(Provider):
    """Register the proxy repository and service."""

    scope = Scope.APP

    repository = provide(ProxyRepository)
    service = provide(ProxyService)
