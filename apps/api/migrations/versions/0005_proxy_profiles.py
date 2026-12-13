"""Move connection settings to reusable proxy profiles."""

from urllib.parse import quote, unquote, urlsplit
from uuid import uuid4

import sqlalchemy as sa
from alembic import context, op

revision = "0005_proxy_profiles"
down_revision = "0004_profile_storage_key"
branch_labels = None
depends_on = None

profiles = sa.table(
    "profiles", sa.column("id"), sa.column("proxy"), sa.column("proxy_id")
)
proxies = sa.table(
    "proxies",
    *(
        sa.column(field)
        for field in (
            "id",
            "name",
            "protocol",
            "host",
            "port",
            "username",
            "password",
            "user_id",
        )
    ),
)


def _legacy_settings(value: str) -> dict:
    """Parse the normalized proxy URLs stored by previous API versions."""
    url = urlsplit(value if "://" in value else f"http://{value}")
    protocol = url.scheme.lower()
    if protocol not in {
        "http",
        "https",
        "socks4",
        "socks4a",
        "socks5",
        "socks5h",
    }:
        raise ValueError("Unsupported protocol")
    if not url.hostname or not url.port:
        raise ValueError("Proxy lacks a host or port")
    username = unquote(url.username) if url.username else None
    password = unquote(url.password) if url.password is not None else None
    if protocol in {"socks4", "socks4a"} and password:
        raise ValueError("SOCKS4 does not support a password")
    return {
        "protocol": protocol,
        "host": url.hostname,
        "port": url.port,
        "username": username if protocol not in {"socks4", "socks4a"} else None,
        "password": password
        if username and protocol not in {"socks4", "socks4a"}
        else None,
        "user_id": username if protocol in {"socks4", "socks4a"} else None,
    }


def upgrade() -> None:
    """Create reusable proxies and migrate existing profile settings."""
    if context.is_offline_mode():
        raise RuntimeError("Proxy data migration needs a live database")
    op.create_table(
        "proxies",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.func.gen_random_uuid(),
        ),
        sa.Column(
            "name", sa.String(128, collation="C"), nullable=False, unique=True
        ),
        sa.Column("protocol", sa.String(8), nullable=False),
        sa.Column("host", sa.Text(), nullable=False),
        sa.Column("port", sa.Integer(), nullable=False),
        sa.Column("username", sa.Text()),
        sa.Column("password", sa.Text()),
        sa.Column("user_id", sa.Text()),
        sa.CheckConstraint(
            "protocol IN ('http', 'https', 'socks4', 'socks4a', "
            "'socks5', 'socks5h')",
            name="ck_proxies_protocol",
        ),
        sa.CheckConstraint("port BETWEEN 1 AND 65535", name="ck_proxies_port"),
    )
    op.add_column("profiles", sa.Column("proxy_id", sa.Uuid()))
    connection = op.get_bind()
    rows = (
        connection.execute(
            sa.select(profiles.c.proxy)
            .where(profiles.c.proxy.is_not(None))
            .distinct()
        )
        .scalars()
        .all()
    )
    for number, value in enumerate(sorted(rows), start=1):
        if value.strip() in {"", "None"}:
            continue
        try:
            settings = _legacy_settings(value.strip())
        except ValueError:
            raise RuntimeError(
                f"Legacy proxy #{number} cannot be migrated safely"
            ) from None
        proxy_id = uuid4()
        connection.execute(
            proxies.insert().values(
                id=proxy_id, name=f"Imported proxy {number}", **settings
            )
        )
        connection.execute(
            profiles.update()
            .where(profiles.c.proxy == value)
            .values(proxy_id=proxy_id)
        )
    op.create_foreign_key(
        "fk_profiles_proxy_id",
        "profiles",
        "proxies",
        ["proxy_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index("ix_profiles_proxy_id", "profiles", ["proxy_id"])
    op.drop_column("profiles", "proxy")


def downgrade() -> None:
    """Restore a URL for each profile assigned to a proxy."""
    if context.is_offline_mode():
        raise RuntimeError("Proxy data migration needs a live database")
    op.add_column("profiles", sa.Column("proxy", sa.Text()))
    connection = op.get_bind()
    rows = connection.execute(sa.select(proxies)).mappings().all()
    for row in rows:
        host = f"[{row['host']}]" if ":" in row["host"] else row["host"]
        username = (
            row["user_id"]
            if row["protocol"] in {"socks4", "socks4a"}
            else row["username"]
        )
        auth = ""
        if username is not None:
            auth = quote(username, safe="")
            if row["password"] is not None:
                auth += f":{quote(row['password'], safe='')}"
            auth += "@"
        url = f"{row['protocol']}://{auth}{host}:{row['port']}"
        connection.execute(
            profiles.update()
            .where(profiles.c.proxy_id == row["id"])
            .values(proxy=url)
        )
    op.drop_index("ix_profiles_proxy_id", table_name="profiles")
    op.drop_constraint("fk_profiles_proxy_id", "profiles", type_="foreignkey")
    op.drop_column("profiles", "proxy_id")
    op.drop_table("proxies")
