from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import Settings
from app.core.database import database_url
from app.features.auth.store import AuthSession
from app.features.browser.repositories.models import BrowserSessionRecord
from app.features.profiles.repositories.models import ProfileRecord
from app.features.proxies.repositories.models import ProxyRecord


def run_migrations() -> None:
    """Generate SQL offline or apply migrations to the configured database."""
    url = database_url(Settings())
    metadata = ProfileRecord.metadata
    assert AuthSession.metadata is metadata
    assert ProxyRecord.metadata is BrowserSessionRecord.metadata is metadata

    if context.is_offline_mode():
        context.configure(url=url, target_metadata=metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = create_engine(
        url, poolclass=pool.NullPool, connect_args={"connect_timeout": 5}
    )
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
