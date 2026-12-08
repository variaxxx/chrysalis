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

    def status(self, name: str) -> LaunchStatus:
        """Report the session state for an existing profile."""
        return self._launcher.status(self._profiles.get(name).name)

    def start(self, name: str) -> LaunchStatus:
        """Launch the browser using the stored profile settings."""
        return self._launcher.start(self._profiles.get(name))

    def stop(self, name: str) -> LaunchStatus:
        """Stop the session for an existing profile."""
        return self._launcher.stop(self._profiles.get(name).name)
