from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, Integer, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from ....core.database import Base
from ..model import (
    ACTIVE_SESSION_STATUSES,
    BrowserSession,
    EndReason,
    SessionStatus,
)


class BrowserSessionRecord(Base):
    """Persist the lifecycle of a browser launch."""

    __tablename__ = "browser_sessions"

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=func.gen_random_uuid()
    )
    profile_id: Mapped[UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="RESTRICT")
    )
    profile_name: Mapped[str] = mapped_column(Text)
    status: Mapped[SessionStatus] = mapped_column(Text)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    end_reason: Mapped[EndReason | None] = mapped_column(Text)
    exit_code: Mapped[int | None] = mapped_column(Integer)

    def to_session(self) -> BrowserSession:
        """Return the domain snapshot for this launch."""
        return BrowserSession(
            id=self.id,
            profile_id=self.profile_id,
            profile_name=self.profile_name,
            status=self.status,
            requested_at=self.requested_at,
            started_at=self.started_at,
            ended_at=self.ended_at,
            end_reason=self.end_reason,
            exit_code=self.exit_code,
        )


active_session_index = Index(
    "uq_browser_sessions_active_profile",
    BrowserSessionRecord.profile_id,
    unique=True,
    postgresql_where=BrowserSessionRecord.status.in_(ACTIVE_SESSION_STATUSES),
)

Index(
    "ix_browser_sessions_profile_history",
    BrowserSessionRecord.profile_id,
    BrowserSessionRecord.requested_at.desc(),
    BrowserSessionRecord.id.desc(),
)
