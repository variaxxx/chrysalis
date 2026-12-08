from uuid import UUID

from sqlalchemy import CheckConstraint, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from ....core.database import Base
from ..model import ProxyConfig


class ProxyRecord(Base):
    """Store reusable proxy connection settings."""

    __tablename__ = "proxies"
    __table_args__ = (
        CheckConstraint(
            "protocol IN ('http', 'https', 'socks4', 'socks4a', "
            "'socks5', 'socks5h')",
            name="ck_proxies_protocol",
        ),
        CheckConstraint("port BETWEEN 1 AND 65535", name="ck_proxies_port"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=func.gen_random_uuid()
    )
    name: Mapped[str] = mapped_column(String(128, collation="C"), unique=True)
    protocol: Mapped[str] = mapped_column(String(8))
    host: Mapped[str] = mapped_column(Text)
    port: Mapped[int]
    username: Mapped[str | None] = mapped_column(Text)
    password: Mapped[str | None] = mapped_column(Text)
    user_id: Mapped[str | None] = mapped_column(Text)

    def to_config(self) -> ProxyConfig:
        """Build the connection configuration for this proxy."""
        return ProxyConfig(
            protocol=self.protocol,
            host=self.host,
            port=self.port,
            username=self.username,
            password=self.password,
            user_id=self.user_id,
        )

    def apply_config(self, config: ProxyConfig) -> None:
        """Apply validated settings to the database record."""
        for field, value in config.worker_payload().items():
            setattr(self, field, value)
