"""Per-profile fingerprint persistence.

Camoufox generates a fresh fingerprint on every launch unless one is passed
in. A profile that keeps its cookies but changes screen, GPU and fonts on each
launch looks like a spoofed browser, so the first launch generates a
fingerprint and every later launch reuses it from the profile's data dir.
"""

import json
import os
import pathlib
from logging import getLogger
from typing import Any

logger = getLogger("browser.fingerprint")
FINGERPRINT_FILE = "fingerprint.json"


def fingerprint_path(profile_dir: str) -> str:
    """Return the path to the saved fingerprint."""
    return os.path.join(profile_dir, FINGERPRINT_FILE)


def load_or_create(profile_dir: str, os_type: str) -> dict[str, Any]:
    """Return the profile's saved fingerprint, generating it on first use."""
    path = pathlib.Path(fingerprint_path(profile_dir))
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.get("os") == os_type and isinstance(
                data.get("fingerprint"), dict
            ):
                return data["fingerprint"]
            logger.info(
                "Fingerprint OS changed for %s, regenerating", profile_dir
            )
        except (OSError, ValueError) as e:
            logger.warning(
                "Unreadable fingerprint in %s (%s), regenerating", path, e
            )

    from camoufox.fingerprints import generate_fingerprint

    fingerprint = generate_fingerprint(os=os_type)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"os": os_type, "fingerprint": fingerprint}),
        encoding="utf-8",
    )
    logger.info("Generated fingerprint for %s (%s)", profile_dir, os_type)
    return fingerprint
