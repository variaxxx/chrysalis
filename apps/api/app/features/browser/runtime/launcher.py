import json
import os
import subprocess
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from logging import getLogger
from typing import Literal
from uuid import UUID

from ....core.config import BrowserSettings
from ...profiles.model import Profile
from ...proxies.model import ProxyConfig
from ..errors import UnsupportedBrowserEngine
from .display import stop_for_runner

LaunchStatus = Literal["starting", "running", "stopping", "stopped", "failed"]
logger = getLogger(__name__)


@dataclass
class BrowserProcess:
    process: subprocess.Popen[str]
    status: LaunchStatus = "starting"


class BrowserLauncher:
    """Manage one Camoufox subprocess per profile."""

    def __init__(self, settings: BrowserSettings) -> None:
        """Initialize the in-memory process registry."""
        self._lock = threading.Lock()
        self.lifecycle_lock = threading.Lock()
        self._settings = settings
        self._sessions: dict[UUID, BrowserProcess] = {}

    def status(self, profile_id: UUID) -> LaunchStatus:
        """Return the latest session status."""
        with self._lock:
            session = self._sessions.get(profile_id)
            return session.status if session else "stopped"

    def is_active(self, profile_id: UUID) -> bool:
        """Check whether the worker is still running or being stopped."""
        with self._lock:
            session = self._sessions.get(profile_id)
            return session is not None and (
                session.status == "stopping" or session.process.poll() is None
            )

    def start(
        self,
        profile: Profile,
        *,
        proxy: ProxyConfig | None,
        on_started: Callable[[datetime], None],
    ) -> LaunchStatus:
        """Start the worker and return immediately while the browser loads."""
        if profile.engine != "camoufox":
            raise UnsupportedBrowserEngine(
                "This profile requires an unsupported browser engine"
            )
        with self._lock:
            session = self._sessions.get(profile.id)
            if session and (
                session.status == "stopping" or session.process.poll() is None
            ):
                return session.status
            process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "app.features.browser.runtime.runner",
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env={
                    key: value
                    for key, value in os.environ.items()
                    if key.upper() != "CHRYSALIS_DATABASE_URL"
                },
            )
            session = BrowserProcess(process)
            self._sessions[profile.id] = session
            threading.Thread(
                target=self._monitor,
                args=(session, on_started),
                daemon=True,
            ).start()
            try:
                if process.stdin is not None:
                    with process.stdin as stream:
                        json.dump(
                            {
                                "profile": profile.browser_payload(),
                                "proxy": proxy.worker_payload()
                                if proxy
                                else None,
                                "settings": self._settings.model_dump(
                                    mode="json"
                                ),
                            },
                            stream,
                        )
            except BrokenPipeError:
                session.status = "failed"
            return session.status

    def stop(self, profile_id: UUID) -> LaunchStatus:
        """Stop the worker before allowing this profile to launch again."""
        with self._lock:
            session = self._sessions.get(profile_id)
            if session is None:
                return "stopped"
            if session.status == "stopping":
                return "stopping"
            session.status = "stopping"
            process = session.process
        try:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        finally:
            with self._lock:
                session.status = (
                    "stopped" if process.poll() is not None else "failed"
                )
        return session.status

    def shutdown(self) -> None:
        """Stop all workers on API shutdown."""
        for profile_id in list(self._sessions):
            self.stop(profile_id)

    def _monitor(
        self,
        session: BrowserProcess,
        on_started: Callable[[datetime], None],
    ) -> None:
        """Read the worker's stdout protocol and reap the process on exit."""
        process = session.process
        if process.stdout is not None:
            with process.stdout as stream:
                for line in stream:
                    if line.strip() == "BROWSER_STARTED":
                        with self._lock:
                            if session.status != "starting":
                                continue
                            launched_at = datetime.now(timezone.utc)
                            session.status = "running"
                        try:
                            on_started(launched_at)
                        except Exception:
                            logger.exception(
                                "Could not save browser launch time"
                            )
        code = process.wait()
        with self._lock:
            stop_for_runner(process.pid)
            if session.status not in {"stopped", "stopping"}:
                session.status = "stopped" if code == 0 else "failed"
