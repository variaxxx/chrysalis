from sqlalchemy import BigInteger, Identity, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ....core.database import Base
from ..model import Profile


class ProfileRecord(Base):
    """Map the PostgreSQL profile registry to the domain model."""

    __tablename__ = "profiles"
    __table_args__ = (
        UniqueConstraint("name_key", name="uq_profiles_name_key"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    name: Mapped[str] = mapped_column(Text(collation="C"))
    name_key: Mapped[str] = mapped_column(Text(collation="C"))
    proxy: Mapped[str | None] = mapped_column(Text)
    os_type: Mapped[str] = mapped_column(Text)
    timezone: Mapped[str | None] = mapped_column(Text)
    locale: Mapped[str | None] = mapped_column(Text)
    engine: Mapped[str] = mapped_column(Text)

    def to_profile(self) -> Profile:
        """Return the domain profile represented by this row."""
        return Profile(
            name=self.name,
            proxy=self.proxy,
            os_type=self.os_type,
            timezone=self.timezone,
            locale=self.locale,
            engine=self.engine,
        )
