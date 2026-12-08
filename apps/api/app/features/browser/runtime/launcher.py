import json
import os
import subprocess
import sys
import threading
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import datetime, timezone
from logging import getLogger
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError

from ....core.config import BrowserSettings
from ...profiles.model import Profile
from ...proxies.model import ProxyConfig
from ..errors import UnsupportedBrowserEngine
from ..model import EndReason, StopReason
from ..repositories.sessions import BrowserSessionRepository
from .display import stop_for_runner

logger = getLogger(__name__)


@dataclass
class BrowserProcess:
    process: subprocess.Popen[str]
    finished: threading.Event = field(default_factory=threading.Event)
    stop_reason: StopReason | None = None


class BrowserLauncher:
    """Supervise Camoufox processes and record their lifecycle events."""

    def __init__(
        self, settings: BrowserSettings, sessions: BrowserSessionRepository
    ) -> None:
        """Initialize the worker registry for this API process."""
        self._lock = threading.Lock()
        self.lifecycle_lock = threading.Lock()
        self._settings = settings
        self._sessions = sessions
        self._workers: dict[UUID, BrowserProcess] = {}

    def start(
        self, session_id: UUID, profile: Profile, *, proxy: ProxyConfig | None
    ) -> None:
        """Start the worker and keep its parent-liveness pipe open."""
        if profile.engine != "camoufox":
            raise UnsupportedBrowserEngine(
                "This profile requires an unsupported browser engine"
            )
        process = subprocess.Popen(
            [sys.executable, "-m", "app.features.browser.runtime.runner"],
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
        worker = BrowserProcess(process)
        with self._lock:
            self._workers[session_id] = worker
        threading.Thread(
            target=self._monitor, args=(session_id, worker), daemon=True
        ).start()
        try:
            if process.stdin is not None:
                payload = {
                    "profile": profile.browser_payload(),
                    "proxy": proxy.worker_payload() if proxy else None,
                    "settings": self._settings.model_dump(mode="json"),
                }
                process.stdin.write(json.dumps(payload) + "\n")
                process.stdin.flush()
        except (BrokenPipeError, OSError, ValueError):
            # The monitor owns the exit transition even if the worker exits
            # before reading the bootstrap payload.
            logger.debug("Browser worker closed its bootstrap pipe")

    def stop(self, session_id: UUID, reason: StopReason = "user_stop") -> None:
        """Stop the worker and wait until its exit is recorded."""
        with self._lock:
            worker = self._workers.get(session_id)
            if worker is None:
                return
            worker.stop_reason = reason
        try:
            self._sessions.mark_stopping(session_id)
        except SQLAlchemyError:
            logger.exception("Could not save stop request for %s", session_id)
        process = worker.process
        if process.poll() is None:
            self._close_input(process)
            try:
                process.wait(timeout=6)
            except subprocess.TimeoutExpired:
                with suppress(ProcessLookupError):
                    process.kill()
                process.wait()
        if not worker.finished.wait(timeout=5):
            stop_for_runner(process.pid)
            self._sessions.finish(
                session_id, "stopped", reason, process.returncode
            )

    def shutdown(self) -> None:
        """Stop all workers before the database pool is disposed."""
        with self.lifecycle_lock:
            with self._lock:
                session_ids = list(self._workers)
            for session_id in session_ids:
                try:
                    self.stop(session_id, "api_shutdown")
                except (OSError, SQLAlchemyError):
                    logger.exception(
                        "Could not stop browser session %s", session_id
                    )

    @staticmethod
    def _close_input(process: subprocess.Popen[str]) -> None:
        """Close the worker pipe to request graceful shutdown."""
        if process.stdin is not None:
            with suppress(OSError):
                process.stdin.close()

    def _monitor(self, session_id: UUID, worker: BrowserProcess) -> None:
        """Read structured worker events and persist the final outcome."""
        process = worker.process
        ready = False
        failure: EndReason | None = None
        try:
            if process.stdout is not None:
                with process.stdout as stream:
                    for line in stream:
                        event = line.strip()
                        if event == "BROWSER_STARTED":
                            ready = True
                            try:
                                self._sessions.mark_running(
                                    session_id, datetime.now(timezone.utc)
                                )
                            except SQLAlchemyError:
                                logger.exception(
                                    "Could not save browser readiness"
                                )
                        elif event == "BROWSER_ERROR:proxy_unreachable":
                            failure = "proxy_unreachable"
            exit_code = process.wait()
            stop_for_runner(process.pid)
            with self._lock:
                reason = worker.stop_reason
            if reason is not None:
                self._sessions.finish(session_id, "stopped", reason, exit_code)
            elif exit_code == 0 and ready:
                self._sessions.finish(
                    session_id, "stopped", "browser_closed", exit_code
                )
            else:
                self._sessions.finish(
                    session_id,
                    "failed",
                    failure or ("process_crashed" if ready else "start_failed"),
                    exit_code,
                )
        except (OSError, SQLAlchemyError):
            logger.exception(
                "Could not finalize browser session %s", session_id
            )
        finally:
            self._close_input(process)
            with self._lock:
                self._workers.pop(session_id, None)
                worker.finished.set()
