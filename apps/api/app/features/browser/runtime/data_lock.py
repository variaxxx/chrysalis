import os
from collections.abc import Generator
from contextlib import contextmanager
from errno import EACCES, EAGAIN
from pathlib import Path
from stat import S_ISREG


class BrowserDataLocked(BlockingIOError):
    """Another process holds the profile's browser-data lock."""


@contextmanager
def lock_browser_data(directory: Path) -> Generator[None, None, None]:
    """Keep workers from opening the same browser data across API restarts."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / ".chrysalis-worker.lock"
    if path.is_symlink():
        raise BrowserDataLocked("Invalid browser data lock")
    flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path, flags, 0o600), "r+b") as lock:
        if not S_ISREG(os.fstat(lock.fileno()).st_mode):
            raise BrowserDataLocked("Invalid browser data lock")
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            if error.errno in {EACCES, EAGAIN}:
                raise BrowserDataLocked("Browser data is in use") from error
            raise
        yield
