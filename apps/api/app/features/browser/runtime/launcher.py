import os
import signal
import subprocess
import sys
import tempfile
import threading
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from datetime import datetime, timezone
from logging import getLogger
from pathlib import Path
from secrets import token_urlsafe
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError

from ....core.config import BrowserSettings
from ...profiles.model import Profile
from ...proxies.model import ProxyConfig
from ..errors import BrowserSessionLimit, UnsupportedBrowserEngine
from ..model import EndReason, StopReason
from ..repositories.sessions import BrowserSessionRepository
from .display import stop_for_runner
from .protocol import (
    BROWSER_STARTED,
    DISPLAY_UNAVAILABLE,
    PROXY_UNREACHABLE,
    WorkerLaunchRequest,
    WorkerProfile,
)
from .xvnc import cleanup_worker, is_private_socket

logger = getLogger(__name__)
WORKER_ERRORS: dict[str, EndReason] = {
    PROXY_UNREACHABLE: "proxy_unreachable",
    DISPLAY_UNAVAILABLE: "display_unavailable",
}


@dataclass(frozen=True)
class BrowserStream:
    """Hold the socket and connection token for a running Xvnc session."""

    socket: Path
    token: str


@dataclass
class BrowserProcess:
    profile_id: UUID
    process: subprocess.Popen[str]
    xvnc_directory: Path | None
    stream_token: str = field(default_factory=lambda: token_urlsafe(32))
    ready: bool = False
    finished: threading.Event = field(default_factory=threading.Event)
    stop_reason: StopReason | None = None


class BrowserLauncher:
    """Supervise Camoufox processes and record their lifecycle events."""

    def __init__(
        self, settings: BrowserSettings, sessions: BrowserSessionRepository
    ) -> None:
        """Initialize the worker registry for this API process."""
        self._lock = threading.Condition()
        self._settings = settings
        self._sessions = sessions
        self._workers: dict[UUID, BrowserProcess] = {}
        self._pending: set[UUID] = set()
        self._closing = False

    @contextmanager
    def reserve_slot(self, profile_id: UUID) -> Generator[None, None, None]:
        """Claim capacity before a launch is recorded in PostgreSQL."""
        with self._lock:
            if self._closing:
                raise BrowserSessionLimit("Browser launcher is shutting down")
            active = self._pending | {
                worker.profile_id for worker in self._workers.values()
            }
            if (
                self._settings.headless == "xvnc"
                and len(active) >= self._settings.xvnc_max_sessions
            ):
                raise BrowserSessionLimit("All TigerVNC sessions are in use")
            self._pending.add(profile_id)
        try:
            yield
        finally:
            with self._lock:
                self._pending.remove(profile_id)
                self._lock.notify_all()

    def stream(self, session_id: UUID) -> BrowserStream | None:
        """Resolve the socket and token only for a live Xvnc worker."""
        with self._lock:
            worker = self._workers.get(session_id)
            if (
                worker is None
                or worker.xvnc_directory is None
                or not worker.ready
                or worker.stop_reason is not None
                or worker.process.poll() is not None
            ):
                return None
            path = worker.xvnc_directory / "rfb.sock"
            if not is_private_socket(path):
                return None
            return BrowserStream(path, worker.stream_token)

    def start(
        self, session_id: UUID, profile: Profile, *, proxy: ProxyConfig | None
    ) -> None:
        """Start the worker and keep its parent-liveness pipe open."""
        if profile.engine != "camoufox":
            raise UnsupportedBrowserEngine(
                "This profile requires an unsupported browser engine"
            )
        worker_profile = WorkerProfile.model_validate(profile)
        directory = None
        if self._settings.headless == "xvnc" and sys.platform == "linux":
            directory = Path(
                tempfile.mkdtemp(prefix="chrysalis-xvnc-", dir="/tmp")
            )
        try:
            request = WorkerLaunchRequest(
                profile=worker_profile,
                proxy=proxy,
                settings=self._settings,
                xvnc_directory=directory,
            ).model_dump_json()
            process = subprocess.Popen(
                [sys.executable, "-m", "app.features.browser.runtime.runner"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                start_new_session=directory is not None,
                env={
                    key: value
                    for key, value in os.environ.items()
                    if key.upper() != "CHRYSALIS_DATABASE_URL"
                },
            )
        except (OSError, ValueError):
            if directory is not None:
                directory.rmdir()
            raise
        worker = BrowserProcess(profile.id, process, directory)
        with self._lock:
            self._workers[session_id] = worker
        try:
            threading.Thread(
                target=self._monitor, args=(session_id, worker), daemon=True
            ).start()
        except RuntimeError as error:
            self._stop_process(worker)
            self._cleanup_worker(worker)
            with self._lock:
                self._workers.pop(session_id)
            raise OSError("Could not start browser worker monitor") from error
        try:
            if process.stdin is not None:
                process.stdin.write(request + "\n")
                process.stdin.flush()
        except (BrokenPipeError, OSError, ValueError):
            # The monitor owns the exit transition even if the worker exits
            # before reading the bootstrap payload.
            logger.debug("Browser worker closed its bootstrap pipe")
            self._close_input(process)

    def stop(self, session_id: UUID, reason: StopReason = "user_stop") -> None:
        """Stop the worker and wait until its exit is recorded."""
        with self._lock:
            worker = self._workers.get(session_id)
            if worker is None:
                return
            first_stop = worker.stop_reason is None
            if first_stop:
                worker.stop_reason = reason
        if first_stop:
            try:
                self._sessions.mark_stopping(session_id)
            except SQLAlchemyError:
                logger.exception(
                    "Could not save stop request for %s", session_id
                )
            self._stop_process(worker)
        if not worker.finished.wait(timeout=5):
            logger.warning(
                "Browser session %s is still being cleaned up", session_id
            )

    def shutdown(self) -> None:
        """Stop all workers before the database pool is disposed."""
        with self._lock:
            self._closing = True
            self._lock.wait_for(lambda: not self._pending)
            session_ids = list(self._workers)
        with ThreadPoolExecutor() as pool:
            stops = {
                id_: pool.submit(self.stop, id_, "api_shutdown")
                for id_ in session_ids
            }
            for session_id, stop in stops.items():
                try:
                    stop.result()
                except (OSError, SQLAlchemyError):
                    logger.exception(
                        "Could not stop browser session %s", session_id
                    )

    def _stop_process(self, worker: BrowserProcess) -> None:
        """Close the worker pipe and force termination if it stalls."""
        process = worker.process
        if process.poll() is not None:
            return
        self._close_input(process)
        try:
            process.wait(timeout=12)
        except subprocess.TimeoutExpired:
            with suppress(ProcessLookupError):
                if worker.xvnc_directory is not None:
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
            process.wait()

    @staticmethod
    def _cleanup_worker(worker: BrowserProcess) -> None:
        """Remove the resources owned by the exited worker."""
        if worker.xvnc_directory is not None:
            cleanup_worker(worker.xvnc_directory, worker.process.pid)
        else:
            stop_for_runner(worker.process.pid)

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
                        if event == BROWSER_STARTED:
                            try:
                                ready = self._sessions.mark_running(
                                    session_id, datetime.now(timezone.utc)
                                )
                            except SQLAlchemyError:
                                logger.exception(
                                    "Could not save browser readiness"
                                )
                                failure = "start_failed"
                                self._stop_process(worker)
                                break
                            with self._lock:
                                worker.ready = (
                                    ready and worker.stop_reason is None
                                )
                            if not ready:
                                failure = "start_failed"
                                self._stop_process(worker)
                                break
                        elif event in WORKER_ERRORS:
                            failure = WORKER_ERRORS[event]
                        elif event.startswith(
                            ("LAUNCH_FAILED:", "DISPLAY_FAILED:")
                        ):
                            logger.warning(
                                "Browser session %s: %s", session_id, event
                            )
            exit_code = process.wait()
            try:
                self._cleanup_worker(worker)
            except OSError:
                logger.exception(
                    "Could not clean up browser session %s", session_id
                )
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
