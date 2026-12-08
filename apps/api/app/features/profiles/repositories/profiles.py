from datetime import datetime
from uuid import UUID

from sqlalchemy import or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker

from ..model import Profile
from .models import ProfileRecord, TagRecord, profile_name_index


class ProfileRepository:
    """Persist browser profiles through the PostgreSQL ORM."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        """Use a separate database session per operation."""
        self._sessions = sessions

    def list_profiles(self) -> list[Profile]:
        """Return profiles in creation order."""
        with self._sessions() as session:
            records = session.scalars(
                select(ProfileRecord).order_by(
                    ProfileRecord.created_at, ProfileRecord.id
                )
            )
            return [record.to_profile() for record in records]

    def get(self, profile_id: UUID) -> Profile | None:
        """Find a profile by its primary key."""
        with self._sessions() as session:
            record = session.get(ProfileRecord, profile_id)
            return record.to_profile() if record is not None else None

    def add(self, profile: Profile) -> bool:
        """Atomically enforce case-insensitive profile name uniqueness."""
        statement = (
            insert(ProfileRecord)
            .values(id=profile.id, **profile.to_dict())
            .on_conflict_do_nothing(constraint=profile_name_index)
            .returning(ProfileRecord.id)
        )
        with self._sessions.begin() as session:
            if session.scalar(statement) is None:
                return False
            if profile.tags:
                record = session.get_one(ProfileRecord, profile.id)
                record.tags = self._get_or_create_tags(session, profile.tags)
                profile.tags = [tag.name for tag in record.tags]
            return True

    def list_tags(self) -> list[str]:
        """Return the available tag names in alphabetical order."""
        with self._sessions() as session:
            return list(
                session.scalars(select(TagRecord.name).order_by(TagRecord.name))
            )

    def replace_tags(
        self, profile_id: UUID, names: list[str]
    ) -> Profile | None:
        """Replace all tag links for one profile in a transaction."""
        with self._sessions.begin() as session:
            record = session.get(
                ProfileRecord, profile_id, with_for_update=True
            )
            if record is None:
                return None
            record.tags = self._get_or_create_tags(session, names)
            return record.to_profile()

    def record_launch(self, profile_id: UUID, launched_at: datetime) -> None:
        """Update the last launch time without overwriting a newer event."""
        with self._sessions.begin() as session:
            session.execute(
                update(ProfileRecord)
                .where(
                    ProfileRecord.id == profile_id,
                    or_(
                        ProfileRecord.last_launched_at.is_(None),
                        ProfileRecord.last_launched_at < launched_at,
                    ),
                )
                .values(last_launched_at=launched_at)
            )

    @staticmethod
    def _get_or_create_tags(
        session: Session, names: list[str]
    ) -> list[TagRecord]:
        """Find or create unique tags in a consistent lock order."""
        if not names:
            return []
        unique_names = sorted(set(names))
        session.execute(
            insert(TagRecord)
            .values([{"name": name} for name in unique_names])
            .on_conflict_do_nothing(index_elements=[TagRecord.name])
        )
        return list(
            session.scalars(
                select(TagRecord)
                .where(TagRecord.name.in_(unique_names))
                .order_by(TagRecord.name)
            )
        )
