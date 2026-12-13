"""Per-profile fingerprint persistence.

Camoufox generates a fresh fingerprint on every launch unless one is passed
in. A profile that keeps its cookies but changes screen, GPU and fonts on each
launch looks like a spoofed browser, so the first launch generates a
fingerprint and every later launch reuses it from the profile's data dir.
"""

import json
import os
import pathlib
from dataclasses import dataclass
from logging import getLogger
from math import isfinite
from stat import S_ISREG
from typing import Any

logger = getLogger("browser.fingerprint")
FINGERPRINT_FILE = "fingerprint.json"
MAX_FINGERPRINT_BYTES = 4 * 1024**2


@dataclass(frozen=True)
class FingerprintSummary:
    """Expose selected stored browser fingerprint fields."""

    os: str | None
    platform: str | None
    screen_width: int | None
    screen_height: int | None
    hardware_concurrency: int | None
    available_screen_width: int | None
    available_screen_height: int | None
    color_depth: int | None
    window_width: int | None
    window_height: int | None
    viewport_width: int | None
    viewport_height: int | None
    device_pixel_ratio: float | None
    device_memory_gb: float | None
    max_touch_points: int | None
    os_cpu: str | None
    gpu_vendor: str | None
    gpu_renderer: str | None
    webgl_version: str | None
    webgl2_version: str | None
    stored_user_agent: str | None
    languages: list[str] | None
    stored_locale: str | None
    stored_timezone: str | None


def _read_fingerprint(path: pathlib.Path) -> dict:
    """Read bounded metadata without following a browser-created symlink."""
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Invalid fingerprint path")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    flags |= getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        if not S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("Invalid fingerprint file")
        raw = stream.read(MAX_FINGERPRINT_BYTES + 1)
    if len(raw) > MAX_FINGERPRINT_BYTES:
        raise ValueError("Fingerprint metadata is too large")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise TypeError("Fingerprint file must contain an object")
    return data


def summarize_fingerprint(
    profile_dir: pathlib.Path,
) -> FingerprintSummary | None:
    """Read stored metadata without generating or changing a fingerprint."""
    try:
        data = _read_fingerprint(profile_dir / FINGERPRINT_FILE)
    except (OSError, TypeError, ValueError):
        return None
    fingerprint = data.get("fingerprint")
    if not isinstance(fingerprint, dict):
        return None
    navigator = _section(fingerprint, "navigator")
    screen = _section(fingerprint, "screen")
    window = _section(fingerprint, "window")
    gpu = _section(fingerprint, "gpu")
    webgl = _section(fingerprint, "webgl")
    webgl2 = _section(fingerprint, "webgl2")
    intl = _section(fingerprint, "intl")
    return FingerprintSummary(
        os=_text(data.get("os")),
        platform=_text(navigator.get("platform")),
        screen_width=_positive_int(screen.get("width")),
        screen_height=_positive_int(screen.get("height")),
        hardware_concurrency=_positive_int(
            navigator.get("hardwareConcurrency")
        ),
        available_screen_width=_positive_int(screen.get("availWidth")),
        available_screen_height=_positive_int(screen.get("availHeight")),
        color_depth=_positive_int(screen.get("colorDepth")),
        window_width=_positive_int(window.get("outerWidth")),
        window_height=_positive_int(window.get("outerHeight")),
        viewport_width=_positive_int(window.get("innerWidth")),
        viewport_height=_positive_int(window.get("innerHeight")),
        device_pixel_ratio=_positive_number(window.get("devicePixelRatio")),
        device_memory_gb=_positive_number(navigator.get("deviceMemory")),
        max_touch_points=_nonnegative_int(navigator.get("maxTouchPoints")),
        os_cpu=_text(navigator.get("oscpu")),
        gpu_vendor=_text(gpu.get("vendor")) or _text(webgl.get("vendor")),
        gpu_renderer=_text(gpu.get("renderer")) or _text(webgl.get("renderer")),
        webgl_version=_text(webgl.get("version")),
        webgl2_version=_text(webgl2.get("version")),
        stored_user_agent=_text(navigator.get("userAgent")),
        languages=_text_list(navigator.get("languages"))
        or _text_list(fingerprint.get("languages")),
        stored_locale=_text(intl.get("locale")),
        stored_timezone=_text(intl.get("timeZone")),
    )


def reset_fingerprint(profile_dir: pathlib.Path) -> None:
    """Remove only the persisted fingerprint."""
    (profile_dir / FINGERPRINT_FILE).unlink(missing_ok=True)


def _text(value: object) -> str | None:
    """Return a text field from stored fingerprint data."""
    return value if isinstance(value, str) else None


def _section(fingerprint: dict, key: str) -> dict:
    """Return a structured section or an empty mapping for older data."""
    value = fingerprint.get(key)
    return value if isinstance(value, dict) else {}


def _text_list(value: object) -> list[str] | None:
    """Read the stored list of language codes."""
    if not isinstance(value, list):
        return None
    return [item for item in value if isinstance(item, str)]


def _positive_int(value: object) -> int | None:
    """Return a positive integer from stored fingerprint data."""
    return value if type(value) is int and value > 0 else None


def _nonnegative_int(value: object) -> int | None:
    """Accept zero for fields such as the number of touch points."""
    return value if type(value) is int and value >= 0 else None


def _positive_number(value: object) -> float | None:
    """Return a finite positive measurement from stored device data."""
    if type(value) in (int, float) and value > 0 and isfinite(value):
        return float(value)
    return None


def fingerprint_path(profile_dir: str) -> str:
    """Return the path to the saved fingerprint."""
    return os.path.join(profile_dir, FINGERPRINT_FILE)


def load_or_create(profile_dir: str, os_type: str) -> dict[str, Any]:
    """Return the profile's saved fingerprint, generating it on first use."""
    path = pathlib.Path(fingerprint_path(profile_dir))
    if path.exists():
        try:
            data = _read_fingerprint(path)
            if data.get("os") == os_type and isinstance(
                data.get("fingerprint"), dict
            ):
                return data["fingerprint"]
            logger.info(
                "Fingerprint OS changed for %s, regenerating", profile_dir
            )
        except (OSError, TypeError, ValueError) as e:
            logger.warning(
                "Unreadable fingerprint in %s (%s), regenerating", path, e
            )

    from camoufox.fingerprints import generate_fingerprint

    fingerprint = generate_fingerprint(os=os_type)
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(".tmp")
    try:
        pending.write_text(
            json.dumps({"os": os_type, "fingerprint": fingerprint}),
            encoding="utf-8",
        )
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)
    logger.info("Generated fingerprint for %s (%s)", profile_dir, os_type)
    return fingerprint
