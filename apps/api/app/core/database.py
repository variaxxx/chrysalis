from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import DeclarativeBase

from .config import Settings


class Base(DeclarativeBase):
    """Provide shared metadata for ORM models and migrations."""


def database_url(settings: Settings) -> URL:
    """Select the psycopg driver for the configured PostgreSQL URL."""
    url = make_url(str(settings.database_url.get_secret_value()))
    return url.set(drivername="postgresql+psycopg")
