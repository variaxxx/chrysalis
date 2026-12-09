import os
import shutil
import stat
from pathlib import Path, PureWindowsPath
from typing import BinaryIO, Literal
from zipfile import BadZipFile, ZipFile, ZipInfo
from zlib import error as ZlibError

from pydantic import BaseModel, ConfigDict, ValidationError

from ..errors import InvalidProfileArchive
from ..model import Profile

MAX_ARCHIVE_BYTES = 2 * 1024**3
MAX_EXPANDED_BYTES = 8 * 1024**3
MAX_FILES = 100_000
MAX_MANIFEST_BYTES = 64 * 1024


class ProfileArchiveSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    engine: Literal["camoufox"]
    os_type: Literal["windows", "linux", "macos"]
    locale: str | None
    timezone: str | None


class ProfileArchiveManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format_version: Literal[1]
    profile: ProfileArchiveSettings


def unpack_profile_archive(
    stream: BinaryIO, directory: Path, name: str | None = None
) -> Profile:
    """Validate a version-1 ZIP and extract browser files into staging."""
    try:
        with ZipFile(stream) as archive:
            entries = _validate_entries(archive)
            manifest_data = archive.read("manifest.json")
            manifest = ProfileArchiveManifest.model_validate_json(manifest_data)
            settings = manifest.profile.model_dump()
            if name is not None:
                settings["name"] = name
            profile = Profile(**settings)
            directory.mkdir(mode=0o700)
            for entry, parts in entries:
                target = directory.joinpath(*parts)
                if entry.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with (
                        archive.open(entry) as source,
                        target.open("xb") as destination,
                    ):
                        shutil.copyfileobj(
                            source, destination, length=64 * 1024
                        )
            return profile
    except (ValidationError, ValueError) as error:
        raise InvalidProfileArchive("Invalid profile manifest") from error
    except (BadZipFile, RuntimeError, NotImplementedError, ZlibError) as error:
        raise InvalidProfileArchive(
            "Invalid or unsupported ZIP archive"
        ) from error
    except (FileExistsError, NotADirectoryError) as error:
        raise InvalidProfileArchive(
            "Conflicting paths in profile archive"
        ) from error


def _validate_entries(
    archive: ZipFile,
) -> list[tuple[ZipInfo, tuple[str, ...]]]:
    """Reject unsafe paths, special files and oversized archive entries."""
    entries = archive.infolist()
    if (
        len(entries) > MAX_FILES
        or sum(e.file_size for e in entries) > MAX_EXPANDED_BYTES
    ):
        raise InvalidProfileArchive(
            "Expanded profile archive exceeds its limits"
        )
    if "manifest.json" not in archive.namelist():
        raise InvalidProfileArchive("Profile archive has no manifest.json")
    if archive.getinfo("manifest.json").file_size > MAX_MANIFEST_BYTES:
        raise InvalidProfileArchive("Profile manifest is too large")

    seen: set[tuple[str, ...]] = set()
    browser_files = []
    for entry in entries:
        path = entry.filename.removesuffix("/")
        parts = tuple(path.split("/"))
        if entry.orig_filename != entry.filename or any(
            _unsafe_component(part) for part in parts
        ):
            raise InvalidProfileArchive("Unsafe path in profile archive")
        if parts in seen:
            raise InvalidProfileArchive("Duplicate path in profile archive")
        seen.add(parts)

        mode = stat.S_IFMT(entry.external_attr >> 16)
        expected = stat.S_IFDIR if entry.is_dir() else stat.S_IFREG
        if mode not in {0, expected} or entry.flag_bits & 1:
            raise InvalidProfileArchive("Unsupported file in profile archive")
        if entry.is_dir() and entry.file_size:
            raise InvalidProfileArchive("Invalid directory in profile archive")
        if path == "manifest.json" and not entry.is_dir():
            continue
        if parts[0] != "browser-data" or (
            len(parts) == 1 and not entry.is_dir()
        ):
            raise InvalidProfileArchive("Unexpected file in profile archive")
        browser_files.append((entry, parts[1:]))
    if not browser_files:
        raise InvalidProfileArchive(
            "Profile archive has no browser-data directory"
        )
    return browser_files


def _unsafe_component(part: str) -> bool:
    """Reject components with special filesystem meanings."""
    if part in {"", ".", ".."} or "\\" in part or ":" in part:
        return True
    return os.name == "nt" and (
        part.endswith((" ", ".")) or PureWindowsPath(part).is_reserved()
    )
