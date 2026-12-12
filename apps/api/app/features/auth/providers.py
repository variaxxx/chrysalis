from dishka import Provider, Scope, provide

from .config import AuthSettings
from .service import AuthService
from .store import AuthStore


class AuthProvider(Provider):
    """Provide shared authentication resources."""

    scope = Scope.APP
    store = provide(AuthStore)
    service = provide(AuthService)

    @provide
    def settings(self) -> AuthSettings:
        """Load the authentication settings from the environment."""
        return AuthSettings()
