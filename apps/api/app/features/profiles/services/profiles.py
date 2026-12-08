from datetime import datetime
from uuid import UUID

from ..errors import ProfileAlreadyExists, ProfileNotFound
from ..model import Profile
from ..repositories.profiles import ProfileRepository


class ProfileService:
    """Manage stored browser profiles."""

    def __init__(self, repository: ProfileRepository) -> None:
        """Use the application's profile repository."""
        self._repository = repository

    def list_profiles(self) -> list[Profile]:
        """List the stored profiles."""
        return self._repository.list_profiles()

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

    def replace_tags(self, profile_id: UUID, names: list[str]) -> Profile:
        """Replace the profile's tag selection."""
        profile = self._repository.replace_tags(profile_id, names)
        if profile is None:
            raise ProfileNotFound("Profile not found")
        return profile

    def record_launch(self, profile_id: UUID, launched_at: datetime) -> None:
        """Persist the time when the browser became ready."""
        self._repository.record_launch(profile_id, launched_at)
