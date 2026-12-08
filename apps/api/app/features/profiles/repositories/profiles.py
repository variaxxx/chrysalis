from datetime import datetime
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from ...proxies.errors import ProxyNotFound
from ..errors import ProfileAlreadyExists
from ..model import Profile, ProfileChanges
from .models import ProfileRecord, TagRecord, profile_name_index


class ProfileRepository:
    """Persist browser profiles through the PostgreSQL ORM."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        """Use a separate database session per operation."""
        self._sessions = sessions

    def list_profiles(
        self, *, limit: int, offset: int
    ) -> tuple[list[Profile], int]:
        """Return an ordered page and total from the same database snapshot."""
        with self._sessions() as session:
            session.connection(
                execution_options={"isolation_level": "REPEATABLE READ"}
            )
            total = session.execute(
                select(func.count()).select_from(ProfileRecord)
            ).scalar_one()
            records = session.scalars(
                select(ProfileRecord)
                .order_by(ProfileRecord.created_at, ProfileRecord.id)
                .offset(offset)
                .limit(limit)
            )
            return [record.to_profile() for record in records], total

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
        try:
            with self._sessions.begin() as session:
                if session.scalar(statement) is None:
                    return False
                if profile.tags:
                    record = session.get_one(ProfileRecord, profile.id)
                    record.tags = self._get_or_create_tags(
                        session, profile.tags
                    )
                    profile.tags = [tag.name for tag in record.tags]
                return True
        except IntegrityError as error:
            _raise_profile_conflict(error)
            raise

    def list_tags(self) -> list[str]:
        """Return the available tag names in alphabetical order."""
        with self._sessions() as session:
            return list(
                session.scalars(select(TagRecord.name).order_by(TagRecord.name))
            )

    def update_profile(
        self, profile_id: UUID, changes: ProfileChanges
    ) -> Profile | None:
        """Apply profile settings and tag changes in one transaction."""
        try:
            with self._sessions.begin() as session:
                record = session.get(
                    ProfileRecord, profile_id, with_for_update=True
                )
                if record is None:
                    return None
                for field in (
                    "name",
                    "proxy_id",
                    "os_type",
                    "timezone",
                    "locale",
                ):
                    if field in changes:
                        setattr(record, field, changes[field])
                if "tags" in changes:
                    record.tags = self._get_or_create_tags(
                        session, changes["tags"]
                    )
                return record.to_profile()
        except IntegrityError as error:
            _raise_profile_conflict(error)
            raise

    def delete(self, profile_id: UUID) -> bool:
        """Remove the profile record and its tag links."""
        with self._sessions.begin() as session:
            record = session.get(
                ProfileRecord, profile_id, with_for_update=True
            )
            if record is None:
                return False
            session.delete(record)
            return True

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


def _raise_profile_conflict(error: IntegrityError) -> None:
    """Translate profile constraint violations into domain errors."""
    constraint = getattr(
        getattr(error.orig, "diag", None), "constraint_name", None
    )
    if constraint == profile_name_index.name:
        raise ProfileAlreadyExists("Profile already exists") from error
    if constraint == "fk_profiles_proxy_id":
        raise ProxyNotFound("Proxy not found") from error
