from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session, sessionmaker

from ...profiles.errors import ProfileNotFound
from ...profiles.repositories.models import ProfileRecord
from ..model import ACTIVE_SESSION_STATUSES, BrowserSession, EndReason
from .models import BrowserSessionRecord


def _active(profile_id: UUID):
    """Select the active session for a profile."""
    return select(BrowserSessionRecord).where(
        BrowserSessionRecord.profile_id == profile_id,
        BrowserSessionRecord.status.in_(ACTIVE_SESSION_STATUSES),
    )


class BrowserSessionRepository:
    """Store session transitions and paginated history in PostgreSQL."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        """Use a separate transaction for each lifecycle operation."""
        self._sessions = sessions

    def reserve(self, profile_id: UUID) -> tuple[BrowserSession, bool]:
        """Reserve a launch or return a profile's existing active session."""
        with self._sessions.begin() as session:
            name = session.scalar(
                select(ProfileRecord.name)
                .where(
                    ProfileRecord.id == profile_id,
                    ProfileRecord.deleted_at.is_(None),
                )
                .with_for_update()
            )
            if name is None:
                raise ProfileNotFound("Profile not found")
            active = session.scalar(_active(profile_id))
            if active is not None:
                return active.to_session(), False
            row = BrowserSessionRecord(
                profile_id=profile_id,
                profile_name=name,
                status="starting",
                requested_at=datetime.now(timezone.utc),
            )
            session.add(row)
            session.flush()
            return row.to_session(), True

    def active(self, profile_id: UUID) -> BrowserSession | None:
        """Get the current nonterminal session, if any."""
        with self._sessions() as session:
            row = session.scalar(_active(profile_id))
            return row.to_session() if row is not None else None

    def get(self, session_id: UUID) -> BrowserSession:
        """Read a known session by its ID."""
        with self._sessions() as session:
            row = session.get_one(BrowserSessionRecord, session_id)
            return row.to_session()

    def mark_running(self, session_id: UUID, started_at: datetime) -> bool:
        """Report whether the starting session transitioned to running."""
        with self._sessions.begin() as session:
            profile_id = session.scalar(
                update(BrowserSessionRecord)
                .where(
                    BrowserSessionRecord.id == session_id,
                    BrowserSessionRecord.status == "starting",
                )
                .values(status="running", started_at=started_at)
                .returning(BrowserSessionRecord.profile_id)
            )
            if profile_id is not None:
                session.execute(
                    update(ProfileRecord)
                    .where(
                        ProfileRecord.id == profile_id,
                        or_(
                            ProfileRecord.last_launched_at.is_(None),
                            ProfileRecord.last_launched_at < started_at,
                        ),
                    )
                    .values(last_launched_at=started_at)
                )
        return profile_id is not None

    def mark_stopping(self, session_id: UUID) -> None:
        """Record a stop request for an active worker."""
        with self._sessions.begin() as session:
            session.execute(
                update(BrowserSessionRecord)
                .where(
                    BrowserSessionRecord.id == session_id,
                    BrowserSessionRecord.status.in_(("starting", "running")),
                )
                .values(status="stopping")
            )

    def finish(
        self,
        session_id: UUID,
        status: Literal["stopped", "failed"],
        reason: EndReason,
        exit_code: int | None = None,
    ) -> None:
        """Close a nonterminal session without changing a previous outcome."""
        with self._sessions.begin() as session:
            session.execute(
                update(BrowserSessionRecord)
                .where(
                    BrowserSessionRecord.id == session_id,
                    BrowserSessionRecord.status.in_(ACTIVE_SESSION_STATUSES),
                )
                .values(
                    status=status,
                    ended_at=datetime.now(timezone.utc),
                    end_reason=reason,
                    exit_code=exit_code,
                )
            )

    def interrupt_unfinished(self) -> None:
        """Reconcile sessions left behind by a previous API process."""
        with self._sessions.begin() as session:
            session.execute(
                update(BrowserSessionRecord)
                .where(BrowserSessionRecord.status.in_(ACTIVE_SESSION_STATUSES))
                .values(
                    status="interrupted",
                    ended_at=datetime.now(timezone.utc),
                    end_reason="api_restart",
                )
            )

    def history(
        self, profile_id: UUID, *, limit: int, offset: int
    ) -> tuple[list[BrowserSession], int]:
        """Return a consistent history page, including archived profiles."""
        with self._sessions() as session:
            session.connection(
                execution_options={"isolation_level": "REPEATABLE READ"}
            )
            if (
                session.scalar(
                    select(ProfileRecord.id).where(
                        ProfileRecord.id == profile_id
                    )
                )
                is None
            ):
                raise ProfileNotFound("Profile not found")
            predicate = BrowserSessionRecord.profile_id == profile_id
            total = session.execute(
                select(func.count())
                .select_from(BrowserSessionRecord)
                .where(predicate)
            ).scalar_one()
            rows = session.scalars(
                select(BrowserSessionRecord)
                .where(predicate)
                .order_by(
                    BrowserSessionRecord.requested_at.desc(),
                    BrowserSessionRecord.id.desc(),
                )
                .offset(offset)
                .limit(limit)
            )
            return [row.to_session() for row in rows], total
