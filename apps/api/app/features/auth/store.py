from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, String, delete, func, select, update
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from ...core.database import Base


class AuthSession(Base):
    """Store the active refresh digest for each login."""

    __tablename__ = "auth_sessions"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    subject: Mapped[str] = mapped_column(String(64))
    digest: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True
    )


class AuthStore:
    """Manage refresh allowlist entries in PostgreSQL."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        """Keep the shared session factory."""
        self.sessions = sessions

    def add(
        self, sid: UUID, subject: str, digest: str, expiry: datetime
    ) -> None:
        """Persist a new login."""
        with self.sessions.begin() as db:
            db.add(
                AuthSession(
                    id=sid, subject=subject, digest=digest, expires_at=expiry
                )
            )

    def rotate(
        self, subject: str, old: str, new: str
    ) -> tuple[UUID, datetime] | None:
        """Replace a still-valid digest atomically."""
        with self.sessions.begin() as db:
            row = db.execute(
                update(AuthSession)
                .where(
                    AuthSession.subject == subject,
                    AuthSession.digest == old,
                    AuthSession.expires_at > func.now(),
                )
                .values(digest=new)
                .returning(AuthSession.id, AuthSession.expires_at)
            ).one_or_none()
            return (row.id, row.expires_at) if row else None

    def active(self, sid: UUID, subject: str) -> bool:
        """Check that the login remains active."""
        with self.sessions() as db:
            return (
                db.scalar(
                    select(AuthSession.id).where(
                        AuthSession.id == sid,
                        AuthSession.subject == subject,
                        AuthSession.expires_at > func.now(),
                    )
                )
                is not None
            )

    def revoke(self, subject: str, digest: str) -> None:
        """Remove the login associated with the current refresh token."""
        with self.sessions.begin() as db:
            db.execute(
                delete(AuthSession).where(
                    AuthSession.subject == subject,
                    AuthSession.digest == digest,
                )
            )

    def purge(self) -> None:
        """Delete expired refresh allowlist entries."""
        with self.sessions.begin() as db:
            db.execute(
                delete(AuthSession).where(AuthSession.expires_at <= func.now())
            )
