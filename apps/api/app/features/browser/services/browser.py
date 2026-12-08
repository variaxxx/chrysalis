from functools import partial
from uuid import UUID

from ...profiles.services.profiles import ProfileService
from ..runtime.launcher import BrowserLauncher, LaunchStatus


class BrowserService:
    """Manage sessions for stored browser profiles."""

    def __init__(
        self, profiles: ProfileService, launcher: BrowserLauncher
    ) -> None:
        """Use the profile service and the local browser launcher."""
        self._profiles = profiles
        self._launcher = launcher

    def status(self, profile_id: UUID) -> LaunchStatus:
        """Report the session state for an existing profile."""
        return self._launcher.status(self._profiles.get(profile_id).id)

    def start(self, profile_id: UUID) -> LaunchStatus:
        """Launch the browser using the stored profile settings."""
        with self._launcher.lifecycle_lock:
            return self._launcher.start(
                self._profiles.get(profile_id),
                on_started=partial(self._profiles.record_launch, profile_id),
            )

    def stop(self, profile_id: UUID) -> LaunchStatus:
        """Stop the session for an existing profile."""
        return self._launcher.stop(self._profiles.get(profile_id).id)
