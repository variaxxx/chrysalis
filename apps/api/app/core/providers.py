from collections.abc import Iterator

from dishka import Provider, Scope, provide
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from ..shared.profile_locks import ProfileLocks
from .config import BrowserSettings, Settings
from .database import database_url


class CoreProvider(Provider):
    """Provide configuration and resources shared across features."""

    scope = Scope.APP

    profile_locks = provide(ProfileLocks)

    @provide
    def settings(self) -> Settings:
        """Load the application settings from the environment."""
        return Settings()

    @provide
    def browser_settings(self, settings: Settings) -> BrowserSettings:
        """Derive the settings needed to launch browsers."""
        return settings.browser

    @provide
    def engine(self, settings: Settings) -> Iterator[Engine]:
        """Own the database pool for the application lifetime."""
        engine = create_engine(
            database_url(settings),
            pool_pre_ping=True,
            connect_args={"connect_timeout": 5},
        )
        try:
            yield engine
        finally:
            engine.dispose()

    @provide
    def sessions(self, engine: Engine) -> sessionmaker[Session]:
        """Give repositories a factory for their own transactions."""
        return sessionmaker(engine)
