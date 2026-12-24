"""Start browser commands with a private filesystem and process namespace."""

import os
import subprocess
import sys
from pathlib import Path

PROFILE_DIRECTORY = Path("/profile")
VIEWER_DIRECTORY = Path("/viewer")
_ENVIRONMENT = {
    "PATH",
    "LANG",
    "LC_ALL",
    "CAMOUFOX_EXECUTABLE_PATH",
    "CAMOUFOX_VIRTUAL_DISPLAY_SIZE",
    "CAMOUFOX_VIRTUAL_DISPLAY_COMPOSITE",
    "SSL_CERT_FILE",
}


def enabled() -> bool:
    """Enable mandatory isolation in the production image."""
    return os.environ.get("CHRYSALIS_BROWSER_SANDBOX") == "1"


def worker_environment() -> dict[str, str]:
    """Pass only browser runtime settings to the worker."""
    keys = _ENVIRONMENT
    if not enabled():
        keys = keys | {
            "HOME",
            "DISPLAY",
            "XAUTHORITY",
            "WAYLAND_DISPLAY",
            "XDG_RUNTIME_DIR",
        }
    return {key: value for key, value in os.environ.items() if key in keys}


def worker_command(
    module: str,
    directory: Path,
    *,
    viewer: Path | None = None,
    network_info: int | None = None,
) -> list[str]:
    """Expose one profile and the runtime files required by the worker."""
    command = [sys.executable, "-m", module]
    if not enabled():
        return command

    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.is_symlink() or directory.parent.is_symlink():
        raise OSError("Invalid browser data directory")

    args = [
        "bwrap",
        "--unshare-all",
        "--unshare-user",
        "--disable-userns",
        "--die-with-parent",
        "--uid",
        "65532",
        "--gid",
        "65532",
        "--cap-drop",
        "ALL",
        "--symlink",
        "usr/bin",
        "/bin",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--size",
        "536870912",
        "--tmpfs",
        "/dev/shm",
        "--size",
        "536870912",
        "--tmpfs",
        "/tmp",
        "--perms",
        "01777",
        "--dir",
        "/tmp/.X11-unix",
        "--dir",
        "/var/lib/xkb",
        "--dir",
        "/tmp/home",
        "--setenv",
        "HOME",
        "/tmp/home",
        "--setenv",
        "XDG_CACHE_HOME",
        "/tmp/home/.cache",
        "--setenv",
        "USER",
        "chrysalis",
        "--chdir",
        "/app",
        "--bind",
        str(directory),
        str(PROFILE_DIRECTORY),
    ]
    for path in (
        "/usr",
        "/lib",
        "/etc",
        "/opt/camoufox",
        "/app/app",
        "/app/.venv",
    ):
        args.extend(("--ro-bind", path, path))
    args.extend(("--ro-bind-try", "/lib64", "/lib64"))
    if viewer is not None:
        args.extend(("--bind", str(viewer), str(VIEWER_DIRECTORY)))
        # Both aliases are read-only for the browser.
        for target in ("/viewer/uploads", "/uploads"):
            args.extend(("--ro-bind", str(viewer / "uploads"), target))
    if network_info is not None:
        args.extend(
            (
                "--info-fd",
                str(network_info),
                "--ro-bind",
                "/opt/chrysalis/resolv.conf",
                "/etc/resolv.conf",
            )
        )
    return [*args, "--", *command]


def start_network(pid: int) -> subprocess.Popen[bytes]:
    """Attach outbound networking while keeping loopback private."""
    import fcntl
    import select

    # Ask nsfs for the owning user namespace, even if the worker has nested it.
    read_fd, write_fd = os.pipe()
    bridge = None
    try:
        with open(f"/proc/{pid}/ns/net", "rb") as network:
            user_namespace = fcntl.ioctl(network, 0xB701)  # NS_GET_USERNS
            try:
                bridge = subprocess.Popen(
                    [
                        "slirp4netns",
                        "--configure",
                        "--disable-host-loopback",
                        "--enable-seccomp",
                        "--enable-ipv6",
                        "--netns-type=path",
                        f"--userns-path=/proc/self/fd/{user_namespace}",
                        f"--ready-fd={write_fd}",
                        f"/proc/self/fd/{network.fileno()}",
                        "tap0",
                    ],
                    pass_fds=(user_namespace, network.fileno(), write_fd),
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    env=worker_environment(),
                )
            finally:
                os.close(user_namespace)
        if select.select([read_fd], [], [], 5)[0] and os.read(read_fd, 1):
            return bridge
        raise OSError("Could not configure browser networking")
    except BaseException:
        if bridge is not None:
            stop_network(bridge)
        raise
    finally:
        os.close(write_fd)
        os.close(read_fd)


def stop_network(bridge: subprocess.Popen[bytes]) -> None:
    """Stop the network helper when its browser exits."""
    bridge.terminate()
    try:
        bridge.wait(timeout=2)
    except subprocess.TimeoutExpired:
        bridge.kill()
        bridge.wait()
