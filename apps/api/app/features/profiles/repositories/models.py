from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    Table,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ....core.database import Base
from ..model import Profile

profile_tags = Table(
    "profile_tags",
    Base.metadata,
    Column(
        "profile_id",
        ForeignKey("profiles.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "tag_id",
        ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class TagRecord(Base):
    """Map a tag shared by browser profiles."""

    __tablename__ = "tags"

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=func.gen_random_uuid()
    )
    name: Mapped[str] = mapped_column(String(64, collation="C"), unique=True)


class ProfileRecord(Base):
    """Map the PostgreSQL profile registry to the domain model."""

    __tablename__ = "profiles"

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=func.gen_random_uuid()
    )
    name: Mapped[str] = mapped_column(Text(collation="C"))
    storage_key: Mapped[str] = mapped_column(Text(collation="C"), unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )
    last_launched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    browser_data_purged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    proxy_id: Mapped[UUID | None] = mapped_column(
        ForeignKey(
            "proxies.id", name="fk_profiles_proxy_id", ondelete="RESTRICT"
        ),
        index=True,
    )
    os_type: Mapped[str] = mapped_column(Text)
    timezone: Mapped[str | None] = mapped_column(Text)
    locale: Mapped[str | None] = mapped_column(Text)
    engine: Mapped[str] = mapped_column(Text)
    tags: Mapped[list[TagRecord]] = relationship(
        secondary=profile_tags, lazy="selectin", order_by=TagRecord.name
    )

    def to_profile(self) -> Profile:
        """Return the domain profile represented by this row."""
        return Profile(
            id=self.id,
            name=self.name,
            proxy_id=self.proxy_id,
            os_type=self.os_type,
            timezone=self.timezone,
            locale=self.locale,
            engine=self.engine,
            tags=[tag.name for tag in self.tags],
            last_launched_at=self.last_launched_at,
            storage_key=self.storage_key,
        )


profile_name_index = Index(
    "uq_profiles_lower_name",
    func.lower(ProfileRecord.name.collate("default")),
    unique=True,
    postgresql_where=ProfileRecord.deleted_at.is_(None),
)
