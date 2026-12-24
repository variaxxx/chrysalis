"""Run a private TigerVNC display for one browser worker."""

import asyncio
import os
import secrets
import signal
import stat
import subprocess
import sys
from contextlib import suppress
from pathlib import Path
from shutil import rmtree

WIDTH = 1920
HEIGHT = 1080
# Leave room for window borders and pixel rounding at higher scales.
WINDOW_MARGIN = 8
FRAME_RATE = 30
START_TIMEOUT = 5


class DisplayUnavailable(RuntimeError):
    """The worker could not start or use its Xvnc display."""


class XvncDisplay:
    """Own the X server, window manager and private RFB endpoint."""

    def __init__(self, directory: Path) -> None:
        """Use the session directory allocated by the launcher."""
        self.directory = directory
        self.socket = directory / "rfb.sock"
        self.server: asyncio.subprocess.Process | None = None
        self.window_manager: asyncio.subprocess.Process | None = None

    async def start(self) -> dict[str, str]:
        """Allocate a display and return the environment for Camoufox."""
        if sys.platform != "linux":
            raise DisplayUnavailable("TigerVNC mode requires Linux")
        authority = self.directory / "Xauthority"
        authority.touch(mode=0o600)
        cookie = secrets.token_hex(16)
        # Xvnc needs a server cookie even before it selects a display.
        await asyncio.to_thread(_add_cookie, authority, ":0", cookie)

        display_file = self.directory / "display"
        with display_file.open("wb") as fd:
            self.server = await asyncio.create_subprocess_exec(
                "Xtigervnc",
                "-displayfd",
                str(fd.fileno()),
                "-auth",
                str(authority),
                "-nolisten",
                "tcp",
                "-geometry",
                f"{WIDTH}x{HEIGHT}",
                "-depth",
                "24",
                "-FrameRate",
                str(FRAME_RATE),
                "-rfbport",
                "-1",
                "-rfbunixpath",
                str(self.socket),
                "-rfbunixmode",
                "0600",
                "-SecurityTypes",
                "None",
                "-AlwaysShared",
                "-AcceptCutText=0",
                "-SendCutText=0",
                pass_fds=(fd.fileno(),),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        number = await asyncio.wait_for(
            self._read_display(display_file), timeout=START_TIMEOUT
        )
        x_socket = Path(f"/tmp/.X11-unix/X{number}")
        identity = _socket_identity(x_socket)
        (self.directory / "x-socket").write_text(identity)
        display = f":{number}"
        await asyncio.to_thread(_add_cookie, authority, display, cookie)
        env = {
            **os.environ,
            "DISPLAY": display,
            "XAUTHORITY": str(authority),
            "GDK_BACKEND": "x11",
            "MOZ_ENABLE_WAYLAND": "0",
        }
        env.pop("WAYLAND_DISPLAY", None)
        await asyncio.to_thread(
            subprocess.run,
            ["xdpyinfo"],
            env=env,
            check=True,
            timeout=START_TIMEOUT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self.window_manager = await asyncio.create_subprocess_exec(
            "openbox",
            "--config-file",
            str(Path(__file__).with_name("openbox.xml")),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return env

    async def _read_display(self, path: Path) -> int:
        """Wait for Xvnc to report the display number chosen by Xorg."""
        while self.server is not None and self.server.returncode is None:
            selection = await asyncio.to_thread(path.read_text)
            if selection.endswith("\n") and selection.strip().isdigit():
                return int(selection)
            await asyncio.sleep(0.05)
        raise DisplayUnavailable("TigerVNC exited before choosing a display")

    async def check_socket(self) -> None:
        """Confirm the private socket answers with the RFB greeting."""
        if self.server is None or self.server.returncode is not None:
            raise DisplayUnavailable("TigerVNC exited")
        if not is_private_socket(self.socket):
            raise DisplayUnavailable("TigerVNC socket is unavailable")
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_unix_connection(self.socket), timeout=START_TIMEOUT
            )
            try:
                greeting = await asyncio.wait_for(
                    reader.readexactly(12), timeout=START_TIMEOUT
                )
                if not greeting.startswith(b"RFB "):
                    raise DisplayUnavailable("Invalid TigerVNC greeting")
            finally:
                writer.close()
                await writer.wait_closed()
        except (OSError, EOFError, asyncio.TimeoutError) as error:
            raise DisplayUnavailable(
                "TigerVNC socket is unavailable"
            ) from error

    async def stop(self) -> None:
        """Stop the window manager and X server after the browser closes."""
        try:
            await _terminate(self.window_manager)
        finally:
            await _terminate(self.server)
            _remove_x_socket(self.directory)


def _add_cookie(authority: Path, display: str, cookie: str) -> None:
    """Pass the X11 cookie to xauth over stdin."""
    subprocess.run(
        ["xauth", "-f", str(authority), "source", "-"],
        input=f"add {display} MIT-MAGIC-COOKIE-1 {cookie}\n",
        text=True,
        check=True,
        timeout=START_TIMEOUT,
    )


async def _terminate(process: asyncio.subprocess.Process | None) -> None:
    """Give a child time to exit before sending SIGKILL."""
    if process is None or process.returncode is not None:
        return
    with suppress(ProcessLookupError):
        process.terminate()
    try:
        await asyncio.wait_for(process.wait(), timeout=2)
    except asyncio.TimeoutError:
        with suppress(ProcessLookupError):
            process.kill()
        await process.wait()


def is_private_socket(path: Path) -> bool:
    """Require a Unix socket owned by this user with mode 0600."""
    try:
        info = path.lstat()
    except OSError:
        return False
    return (
        stat.S_ISSOCK(info.st_mode)
        and info.st_uid == os.getuid()
        and stat.S_IMODE(info.st_mode) == 0o600
    )


def _socket_identity(path: Path) -> str:
    """Identify a filesystem socket even if Xorg reuses its display number."""
    info = path.lstat()
    if not stat.S_ISSOCK(info.st_mode):
        raise DisplayUnavailable(f"Invalid X11 socket: {path}")
    return f"{info.st_dev}:{info.st_ino}:{info.st_ctime_ns}"


def _remove_x_socket(directory: Path) -> None:
    """Remove the recorded X11 socket left by a dead Xvnc."""
    with suppress(OSError, ValueError, DisplayUnavailable):
        display = int((directory / "display").read_text())
        recorded = (directory / "x-socket").read_text()
        socket = Path(f"/tmp/.X11-unix/X{display}")
        if _socket_identity(socket) == recorded:
            socket.unlink()


def cleanup_worker(directory: Path, runner_pid: int) -> None:
    """Clean up the worker group and its runtime files."""
    with suppress(ProcessLookupError):
        os.killpg(runner_pid, signal.SIGKILL)
    _remove_x_socket(directory)
    with suppress(FileNotFoundError):
        rmtree(directory)
