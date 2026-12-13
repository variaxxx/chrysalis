from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from ...browser.model import ACTIVE_SESSION_STATUSES
from ...browser.repositories.models import BrowserSessionRecord
from ...proxies.errors import ProxyNotFound
from ..errors import ProfileAlreadyExists, ProfileInUse
from ..model import Profile, ProfileChanges
from .models import ProfileRecord, TagRecord, profile_name_index


class ProfileRepository:
    """Persist browser profiles through the PostgreSQL ORM."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        """Use a separate database session per operation."""
        self._sessions = sessions

    def list_profiles(
        self,
        *,
        limit: int,
        offset: int,
        q: str | None = None,
        os_type: Literal["windows", "macos", "linux"] | None = None,
        tag: str | None = None,
        proxy_id: UUID | None = None,
        sort: Literal["created_at", "name", "last_launched_at"] = "created_at",
        order: Literal["asc", "desc"] = "asc",
    ) -> tuple[list[Profile], int]:
        """Return an ordered page and total from the same database snapshot."""
        with self._sessions() as session:
            session.connection(
                execution_options={"isolation_level": "REPEATABLE READ"}
            )
            filters = [ProfileRecord.deleted_at.is_(None)]
            if term := (q or "").strip():
                filters.append(
                    or_(
                        ProfileRecord.name.collate("default").icontains(
                            term, autoescape=True
                        ),
                        ProfileRecord.tags.any(
                            TagRecord.name.collate("default").icontains(
                                term, autoescape=True
                            )
                        ),
                    )
                )
            if os_type is not None:
                filters.append(ProfileRecord.os_type == os_type)
            if tag is not None:
                filters.append(ProfileRecord.tags.any(TagRecord.name == tag))
            if proxy_id is not None:
                filters.append(ProfileRecord.proxy_id == proxy_id)
            column = {
                "created_at": ProfileRecord.created_at,
                "name": ProfileRecord.name,
                "last_launched_at": ProfileRecord.last_launched_at,
            }[sort]
            ordering = column.desc() if order == "desc" else column.asc()
            if sort == "last_launched_at":
                ordering = ordering.nulls_last()
            total = session.execute(
                select(func.count()).select_from(ProfileRecord).where(*filters)
            ).scalar_one()
            records = session.scalars(
                select(ProfileRecord)
                .where(*filters)
                .order_by(ordering, ProfileRecord.id)
                .offset(offset)
                .limit(limit)
            )
            profiles = [record.to_profile() for record in records]
            self._add_session_states(session, profiles)
            return profiles, total

    def get(self, profile_id: UUID) -> Profile | None:
        """Find a profile by its primary key."""
        with self._sessions() as session:
            record = session.get(ProfileRecord, profile_id)
            if record is None or record.deleted_at is not None:
                return None
            profile = record.to_profile()
            self._add_session_states(session, [profile])
            return profile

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
                if record is None or record.deleted_at is not None:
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
                profile = record.to_profile()
                self._add_session_states(session, [profile])
                return profile
        except IntegrityError as error:
            _raise_profile_conflict(error)
            raise

    def deletion_target(self, profile_id: UUID) -> tuple[str, bool] | None:
        """Read the storage key and cleanup state, including archived rows."""
        with self._sessions() as session:
            record = session.get(ProfileRecord, profile_id)
            if record is None:
                return None
            return record.storage_key, record.browser_data_purged_at is not None

    def pending_purges(self) -> list[tuple[UUID, str]]:
        """List archived profiles whose files still need cleanup."""
        with self._sessions() as session:
            rows = session.execute(
                select(ProfileRecord.id, ProfileRecord.name)
                .where(
                    ProfileRecord.deleted_at.is_not(None),
                    ProfileRecord.browser_data_purged_at.is_(None),
                )
                .order_by(ProfileRecord.deleted_at, ProfileRecord.id)
            )
            return [(row.id, row.name) for row in rows]

    def mark_purged(self, profile_id: UUID) -> None:
        """Record completed cleanup for an archived profile."""
        with self._sessions.begin() as session:
            record = session.get(
                ProfileRecord, profile_id, with_for_update=True
            )
            if record is not None and record.deleted_at is not None:
                record.browser_data_purged_at = datetime.now(timezone.utc)

    def delete(self, profile_id: UUID) -> bool:
        """Archive the profile so its session history remains accessible."""
        with self._sessions.begin() as session:
            record = session.get(
                ProfileRecord, profile_id, with_for_update=True
            )
            if record is None:
                return False
            active = session.scalar(
                select(BrowserSessionRecord.id).where(
                    BrowserSessionRecord.profile_id == profile_id,
                    BrowserSessionRecord.status.in_(ACTIVE_SESSION_STATUSES),
                )
            )
            if active is not None:
                raise ProfileInUse(
                    "Stop the browser before deleting this profile"
                )
            if record.deleted_at is not None:
                return True
            record.deleted_at = datetime.now(timezone.utc)
            record.proxy_id = None
            record.tags.clear()
            return True

    @staticmethod
    def _add_session_states(session: Session, profiles: list[Profile]) -> None:
        """Load current states for a page of profiles in one query."""
        if not profiles:
            return
        states = {
            row.profile_id: row
            for row in session.execute(
                select(
                    BrowserSessionRecord.profile_id,
                    BrowserSessionRecord.id,
                    BrowserSessionRecord.status,
                ).where(
                    BrowserSessionRecord.profile_id.in_(
                        [p.id for p in profiles]
                    ),
                    BrowserSessionRecord.status.in_(ACTIVE_SESSION_STATUSES),
                )
            )
        }
        for profile in profiles:
            if (state := states.get(profile.id)) is not None:
                profile.browser_status = state.status
                profile.current_session_id = state.id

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
