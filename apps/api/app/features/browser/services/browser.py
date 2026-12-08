from functools import partial
from uuid import UUID

from ...profiles.services.profiles import ProfileService
from ...proxies.services.proxies import ProxyService
from ..runtime.launcher import BrowserLauncher, LaunchStatus


class BrowserService:
    """Manage sessions for stored browser profiles."""

    def __init__(
        self,
        profiles: ProfileService,
        proxies: ProxyService,
        launcher: BrowserLauncher,
    ) -> None:
        """Use the profile service and the local browser launcher."""
        self._profiles = profiles
        self._proxies = proxies
        self._launcher = launcher

    def status(self, profile_id: UUID) -> LaunchStatus:
        """Report the session state for an existing profile."""
        return self._launcher.status(self._profiles.get(profile_id).id)

    def start(self, profile_id: UUID) -> LaunchStatus:
        """Launch the browser using the stored profile settings."""
        with self._launcher.lifecycle_lock:
            profile = self._profiles.get(profile_id)
            proxy = (
                self._proxies.get(profile.proxy_id).to_config()
                if profile.proxy_id
                else None
            )
            return self._launcher.start(
                profile,
                proxy=proxy,
                on_started=partial(self._profiles.record_launch, profile_id),
            )

    def stop(self, profile_id: UUID) -> LaunchStatus:
        """Stop the session for an existing profile."""
        return self._launcher.stop(self._profiles.get(profile_id).id)
