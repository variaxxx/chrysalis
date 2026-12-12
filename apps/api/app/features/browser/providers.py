from collections.abc import Iterator

from dishka import Provider, Scope, provide

from ...core.config import BrowserSettings
from .repositories.sessions import BrowserSessionRepository
from .runtime.launcher import BrowserLauncher
from .services.browser import BrowserService


class BrowserProvider(Provider):
    """Provide the session service and its shared launcher."""

    scope = Scope.APP

    sessions = provide(BrowserSessionRepository)
    service = provide(BrowserService)

    @provide
    def launcher(
        self, settings: BrowserSettings, sessions: BrowserSessionRepository
    ) -> Iterator[BrowserLauncher]:
        """Stop all browser workers before releasing the database pool."""
        launcher = BrowserLauncher(settings, sessions)
        try:
            yield launcher
        finally:
            launcher.shutdown()
