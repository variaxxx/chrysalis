import json
import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryFile
from typing import BinaryIO
from zipfile import ZIP_DEFLATED, ZipFile

from ..model import Profile

_BROWSER_LOCKS = {
    ".chrysalis-worker.lock",
    ".parentlock",
    "parent.lock",
    "lock",
}


@dataclass
class ProfileArchive:
    """Hold the temporary ZIP until the response is sent."""

    stream: BinaryIO
    filename: str
    size: int

    def chunks(self) -> Iterator[bytes]:
        """Read the ZIP in chunks and close it when the download finishes."""
        with self.stream:
            while chunk := self.stream.read(64 * 1024):
                yield chunk


def build_profile_archive(
    profile: Profile, directory: Path, archive_dir: Path
) -> ProfileArchive:
    """Package the selected profile metadata and its browser data."""
    # The response takes ownership of the stream after the ZIP is complete.
    stream = TemporaryFile(mode="w+b", dir=archive_dir)  # noqa: SIM115
    try:
        manifest = {
            "format_version": 1,
            "profile": {
                "name": profile.name,
                "engine": profile.engine,
                "os_type": profile.os_type,
                "locale": profile.locale,
                "timezone": profile.timezone,
            },
        }
        with ZipFile(
            stream,
            "w",
            compression=ZIP_DEFLATED,
            compresslevel=3,
            strict_timestamps=False,
        ) as archive:
            archive.writestr(
                "manifest.json", json.dumps(manifest, ensure_ascii=False)
            )
            archive.writestr("browser-data/", b"")
            if directory.is_symlink():
                raise OSError("Profile data directory must not be a symlink")
            if directory.exists():
                _write_browser_data(archive, directory)
        size = stream.tell()
        stream.seek(0)
        return ProfileArchive(stream, f"{profile.name}.zip", size)
    except BaseException:
        stream.close()
        raise


def _write_browser_data(archive: ZipFile, directory: Path) -> None:
    """Copy regular files and directories without following symlinks."""
    for root, dirs, names in os.walk(directory, onerror=_raise_walk_error):
        path = Path(root)
        dirs[:] = [name for name in dirs if not (path / name).is_symlink()]
        relative = path.relative_to(directory)
        if path != directory:
            archive.write(path, f"browser-data/{relative.as_posix()}/")
        for name in names:
            if path == directory and name in _BROWSER_LOCKS:
                continue
            entry = path / name
            if not entry.is_symlink() and entry.is_file():
                relative_file = entry.relative_to(directory).as_posix()
                archive.write(entry, f"browser-data/{relative_file}")


def _raise_walk_error(error: OSError) -> None:
    """Fail the export when a directory cannot be read."""
    raise error
