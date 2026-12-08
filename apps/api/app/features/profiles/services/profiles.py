from ..errors import ProfileAlreadyExists, ProfileNotFound
from ..model import Profile
from ..repositories.profiles import ProfileRepository


class ProfileService:
    """Manage stored browser profiles."""

    def __init__(self, repository: ProfileRepository) -> None:
        """Use the application's profile repository."""
        self._repository = repository

    def list(self) -> list[Profile]:
        """List the stored profiles."""
        return self._repository.list()

    def get(self, name: str) -> Profile:
        """Get a profile or report that it is missing."""
        profile = self._repository.get(name)
        if profile is None:
            raise ProfileNotFound("Profile not found")
        return profile

    def create(self, profile: Profile) -> Profile:
        """Save a new profile with a unique name."""
        if not self._repository.add(profile):
            raise ProfileAlreadyExists("Profile already exists")
        return profile
