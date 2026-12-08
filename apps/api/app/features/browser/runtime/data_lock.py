import os
from collections.abc import Generator
from contextlib import contextmanager
from errno import EACCES, EAGAIN
from pathlib import Path


class BrowserDataLocked(BlockingIOError):
    """Another process holds the profile's browser-data lock."""


@contextmanager
def lock_browser_data(directory: Path) -> Generator[None, None, None]:
    """Keep workers from opening the same browser data across API restarts."""
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".chrysalis-worker.lock").open("a+b") as lock:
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
