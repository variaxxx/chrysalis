from datetime import datetime
from uuid import UUID

from ...browser.runtime.launcher import BrowserLauncher
from ..errors import ProfileAlreadyExists, ProfileInUse, ProfileNotFound
from ..model import Profile, ProfileChanges
from ..repositories.profiles import ProfileRepository


class ProfileService:
    """Manage stored browser profiles."""

    def __init__(
        self, repository: ProfileRepository, launcher: BrowserLauncher
    ) -> None:
        """Use the shared profile repository and browser launcher."""
        self._repository = repository
        self._launcher = launcher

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
            if self._launcher.is_active(profile_id):
                raise ProfileInUse(
                    "Stop the browser before deleting this profile"
                )
            if not self._repository.delete(profile_id):
                raise ProfileNotFound("Profile not found")

    def record_launch(self, profile_id: UUID, launched_at: datetime) -> None:
        """Persist the time when the browser became ready."""
        self._repository.record_launch(profile_id, launched_at)
