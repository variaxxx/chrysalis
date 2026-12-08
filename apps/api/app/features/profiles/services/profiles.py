from uuid import UUID

from ....core.config import BrowserSettings
from ...browser.helpers.fingerprint import (
    FingerprintSummary,
    reset_fingerprint,
    summarize_fingerprint,
)
from ...browser.runtime.data_lock import BrowserDataLocked, lock_browser_data
from ...browser.runtime.launcher import BrowserLauncher
from ..errors import ProfileAlreadyExists, ProfileInUse, ProfileNotFound
from ..model import Profile, ProfileChanges
from ..repositories.profiles import ProfileRepository


class ProfileService:
    """Manage stored browser profiles."""

    def __init__(
        self,
        repository: ProfileRepository,
        launcher: BrowserLauncher,
        settings: BrowserSettings,
    ) -> None:
        """Use the shared profile repository and browser launcher."""
        self._repository = repository
        self._launcher = launcher
        self._settings = settings

    def list_profiles(
        self, *, limit: int, offset: int
    ) -> tuple[list[Profile], int]:
        """List a page of profiles and the total size of the registry."""
        return self._repository.list_profiles(limit=limit, offset=offset)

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
        """Remove a profile after checking for an active browser."""
        with self._launcher.lifecycle_lock:
            if not self._repository.delete(profile_id):
                raise ProfileNotFound("Profile not found")

    def fingerprint(self, profile_id: UUID) -> FingerprintSummary | None:
        """Return the summary stored in the profile's browser directory."""
        profile = self.get(profile_id)
        directory = self._settings.profile_directory(
            profile.storage_key or str(profile.id)
        )
        return summarize_fingerprint(directory)

    def reset_fingerprint(self, profile_id: UUID) -> None:
        """Clear the stored fingerprint while no worker can use the data."""
        with self._launcher.lifecycle_lock:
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
