from logging import getLogger
from uuid import UUID

from ...profiles.services.profiles import ProfileService
from ...proxies.errors import ProxyNotFound
from ...proxies.services.proxies import ProxyService
from ..errors import UnsupportedBrowserEngine
from ..model import BrowserSession
from ..repositories.sessions import BrowserSessionRepository
from ..runtime.launcher import BrowserLauncher

logger = getLogger(__name__)


class BrowserService:
    """Manage current browser sessions and read their history."""

    def __init__(
        self,
        profiles: ProfileService,
        proxies: ProxyService,
        sessions: BrowserSessionRepository,
        launcher: BrowserLauncher,
    ) -> None:
        """Use shared profile, proxy and session resources."""
        self._profiles = profiles
        self._proxies = proxies
        self._sessions = sessions
        self._launcher = launcher

    def status(self, profile_id: UUID) -> BrowserSession | None:
        """Return the active session for an existing profile."""
        self._profiles.get(profile_id)
        return self._sessions.active(profile_id)

    def start(self, profile_id: UUID) -> BrowserSession:
        """Reserve a session once and launch the worker."""
        with self._launcher.lifecycle_lock:
            profile = self._profiles.get(profile_id)
            active = self._sessions.active(profile_id)
            if active is not None:
                return active
            self._launcher.check_capacity()
            session, created = self._sessions.reserve(profile_id)
            if not created:
                return session
            try:
                proxy = (
                    self._proxies.get(profile.proxy_id).to_config()
                    if profile.proxy_id
                    else None
                )
                self._launcher.start(session.id, profile, proxy=proxy)
            except UnsupportedBrowserEngine:
                self._sessions.finish(session.id, "failed", "start_failed")
                raise
            except OSError:
                logger.warning("Could not spawn session %s", session.id)
                self._sessions.finish(
                    session.id, "failed", "worker_spawn_failed"
                )
            except (ValueError, ProxyNotFound):
                self._sessions.finish(session.id, "failed", "start_failed")
            return self._sessions.get(session.id)

    def stop(self, profile_id: UUID) -> BrowserSession | None:
        """Request a stop and return the session's resulting state."""
        with self._launcher.lifecycle_lock:
            session = self.status(profile_id)
        if session is None:
            return None
        self._launcher.stop(session.id)
        return self._sessions.get(session.id)

    def history(
        self, profile_id: UUID, *, limit: int, offset: int
    ) -> tuple[list[BrowserSession], int]:
        """Read history for a current or archived profile."""
        return self._sessions.history(profile_id, limit=limit, offset=offset)
