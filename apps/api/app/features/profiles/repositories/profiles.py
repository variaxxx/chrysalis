from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker

from ..model import Profile
from .models import ProfileRecord


class ProfileRepository:
    """Persist browser profiles through the PostgreSQL ORM."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        """Use a separate database session per operation."""
        self._sessions = sessions

    def list(self) -> list[Profile]:
        """Return profiles in creation order."""
        with self._sessions() as session:
            records = session.scalars(
                select(ProfileRecord).order_by(ProfileRecord.id)
            )
            return [record.to_profile() for record in records]

    def get(self, name: str) -> Profile | None:
        """Find a profile by its exact name."""
        with self._sessions() as session:
            record = session.scalar(
                select(ProfileRecord).where(
                    ProfileRecord.name_key == name.casefold(),
                    ProfileRecord.name == name,
                )
            )
            return record.to_profile() if record is not None else None

    def add(self, profile: Profile) -> bool:
        """Atomically enforce case-insensitive profile name uniqueness."""
        statement = (
            insert(ProfileRecord)
            .values(name_key=profile.name.casefold(), **profile.to_dict())
            .on_conflict_do_nothing(constraint="uq_profiles_name_key")
            .returning(ProfileRecord.id)
        )
        with self._sessions.begin() as session:
            return session.scalar(statement) is not None
