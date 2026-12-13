from collections.abc import Generator
from contextlib import contextmanager, nullcontext
from errno import EDQUOT, ENOSPC
from logging import getLogger
from pathlib import Path
from shutil import rmtree
from tempfile import TemporaryDirectory
from typing import BinaryIO, Literal
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError

from ....core.config import BrowserSettings
from ....shared.profile_locks import ProfileLocks
from ...browser.helpers import cookies
from ...browser.helpers.fingerprint import (
    FingerprintSummary,
    reset_fingerprint,
    summarize_fingerprint,
)
from ...browser.runtime.data_lock import BrowserDataLocked, lock_browser_data
from ..errors import (
    ArchiveStorageFull,
    ProfileAlreadyExists,
    ProfileCleanupError,
    ProfileInUse,
    ProfileNotFound,
)
from ..helpers.export import ProfileArchive, build_profile_archive
from ..helpers.import_archive import unpack_profile_archive
from ..model import Profile, ProfileChanges, validate_profile_name
from ..repositories.profiles import ProfileRepository

logger = getLogger(__name__)


class ProfileService:
    """Manage stored browser profiles."""

    def __init__(
        self,
        repository: ProfileRepository,
        profile_locks: ProfileLocks,
        settings: BrowserSettings,
    ) -> None:
        """Use the shared repository and profile locks."""
        self._repository = repository
        self._profile_locks = profile_locks
        self._settings = settings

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
        """List a page of profiles and the total size of the registry."""
        return self._repository.list_profiles(
            limit=limit,
            offset=offset,
            q=q,
            os_type=os_type,
            tag=tag,
            proxy_id=proxy_id,
            sort=sort,
            order=order,
        )

    def get(self, profile_id: UUID) -> Profile:
        """Get a profile by ID or report that it is missing."""
        profile = self._repository.get(profile_id)
        if profile is None:
            raise ProfileNotFound("Profile not found")
        return profile

    def create(self, profile: Profile) -> Profile:
        """Save a new profile with a unique name."""
        if not self._repository.add(profile):
            raise ProfileAlreadyExists("Profile already exists")
        return profile

    def list_tags(self) -> list[str]:
        """List every tag available for assignment."""
        return self._repository.list_tags()

    def update(self, profile_id: UUID, changes: ProfileChanges) -> Profile:
        """Apply changes to an existing profile."""
        profile = self._repository.update_profile(profile_id, changes)
        if profile is None:
            raise ProfileNotFound("Profile not found")
        return profile

    def delete(self, profile_id: UUID) -> None:
        """Archive a stopped profile and remove its persistent browser data."""
        with self._profile_locks.for_profile(profile_id):
            target = self._repository.deletion_target(profile_id)
            if target is None:
                raise ProfileNotFound("Profile not found")
            storage_key, purged = target
            if purged:
                return
            directory = self._settings.profile_directory(
                validate_profile_name(storage_key)
            )
            if directory.is_symlink() or directory.parent.is_symlink():
                raise ProfileCleanupError("Invalid browser data directory")
            archived = False
            try:
                lock = (
                    lock_browser_data(directory)
                    if directory.exists()
                    else nullcontext()
                )
                with lock:
                    if not self._repository.delete(profile_id):
                        raise ProfileNotFound("Profile not found")
                    archived = True
                    if directory.exists():
                        rmtree(directory)
                    self._repository.mark_purged(profile_id)
            except BrowserDataLocked as error:
                raise ProfileInUse("Browser data is still in use") from error
            except (OSError, SQLAlchemyError) as error:
                logger.exception("Could not clean up profile %s", profile_id)
                if archived:
                    raise ProfileCleanupError(
                        "Profile removed from the list. Browser file cleanup "
                        "is incomplete. Retry or run the maintenance command."
                    ) from error
                raise ProfileCleanupError(
                    "Could not delete the profile. Try again."
                ) from error

    def pending_purges(self) -> list[tuple[UUID, str]]:
        """List profiles eligible for the maintenance command."""
        return self._repository.pending_purges()

    @contextmanager
    def archive_storage(self) -> Generator[Path, None, None]:
        """Use private disk storage and translate disk capacity errors."""
        directory = self._settings.state_dir / "archive-tmp"
        try:
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            if directory.is_symlink():
                raise OSError("Archive storage must not be a symlink")
            yield directory
        except OSError as error:
            if error.errno in {ENOSPC, EDQUOT}:
                raise ArchiveStorageFull(
                    "Not enough disk space for the profile archive."
                ) from error
            raise

    def _build_archive(
        self, profile: Profile, directory: Path
    ) -> ProfileArchive:
        """Build the download in the configured disk storage."""
        with self.archive_storage() as archive_dir:
            return build_profile_archive(profile, directory, archive_dir)

    def fingerprint(self, profile_id: UUID) -> FingerprintSummary | None:
        """Return the summary stored in the profile's browser directory."""
        profile = self.get(profile_id)
        directory = self._settings.profile_directory(
            profile.storage_key or str(profile.id)
        )
        return summarize_fingerprint(directory)

    def export(self, profile_id: UUID) -> ProfileArchive:
        """Snapshot a stopped profile without racing a browser launch."""
        with self._profile_locks.for_profile(profile_id):
            profile = self.get(profile_id)
            if profile.current_session_id is not None:
                raise ProfileInUse(
                    "Stop the browser before exporting this profile"
                )
            directory = self._settings.profile_directory(
                profile.storage_key or str(profile.id)
            )
            if directory.is_symlink() or not directory.exists():
                return self._build_archive(profile, directory)
            try:
                with lock_browser_data(directory):
                    return self._build_archive(profile, directory)
            except BrowserDataLocked as error:
                raise ProfileInUse("Browser data is still in use") from error

    def import_archive(self, stream: BinaryIO, name: str | None) -> Profile:
        """Restore browser data under a new profile ID."""
        browser_data = self._settings.state_dir / "browser-data"
        browser_data.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".import-", dir=browser_data) as staging:
            extracted = Path(staging) / "browser-data"
            profile = unpack_profile_archive(stream, extracted, name)
            target = self._settings.profile_directory(str(profile.id))
            with self._profile_locks.for_profile(profile.id):
                if target.exists() or target.is_symlink():
                    raise FileExistsError(
                        "Profile data directory already exists"
                    )
                extracted.rename(target)
                try:
                    return self.create(profile)
                except BaseException:
                    rmtree(target)
                    raise

    def export_cookies(
        self, profile_id: UUID, domains: list[str]
    ) -> list[dict]:
        """Read cookies while the profile has no running browser."""
        with self._cookie_data(profile_id, create=False) as (
            profile,
            directory,
        ):
            return cookies.export_cookies(directory, profile.os_type, domains)

    def import_cookies(self, profile_id: UUID, entries: list[dict]) -> None:
        """Merge cookies while the profile has no running browser."""
        with self._cookie_data(profile_id, create=bool(entries)) as (
            profile,
            directory,
        ):
            if entries:
                cookies.import_cookies(directory, profile.os_type, entries)

    @contextmanager
    def _cookie_data(
        self, profile_id: UUID, *, create: bool
    ) -> Generator[tuple[Profile, Path], None, None]:
        """Hold the profile data lock for an offline cookie operation."""
        with self._profile_locks.for_profile(profile_id):
            profile = self.get(profile_id)
            if profile.current_session_id is not None:
                raise ProfileInUse(
                    "Stop the browser before accessing its cookies"
                )
            directory = self._settings.profile_directory(
                profile.storage_key or str(profile.id)
            )
            if directory.is_symlink():
                raise cookies.CookieStoreError("Invalid browser data directory")
            if not create and not directory.exists():
                yield profile, directory
                return
            try:
                with lock_browser_data(directory):
                    yield profile, directory
            except BrowserDataLocked as error:
                raise ProfileInUse("Browser data is still in use") from error

    def reset_fingerprint(self, profile_id: UUID) -> None:
        """Clear the stored fingerprint while no worker can use the data."""
        with self._profile_locks.for_profile(profile_id):
            profile = self.get(profile_id)
            if profile.current_session_id is not None:
                raise ProfileInUse(
                    "Stop the browser before resetting its fingerprint"
                )
            directory = self._settings.profile_directory(
                profile.storage_key or str(profile.id)
            )
            if directory.is_dir():
                try:
                    with lock_browser_data(directory):
                        reset_fingerprint(directory)
                except BrowserDataLocked as error:
                    raise ProfileInUse(
                        "Browser data is still in use"
                    ) from error
