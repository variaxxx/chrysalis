import re
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import TypedDict
from uuid import UUID, uuid4

from ..browser.model import SessionStatus


class ProfileChanges(TypedDict, total=False):
    name: str
    proxy_id: UUID | None
    os_type: str
    timezone: str | None
    locale: str | None
    tags: list[str]


def validate_profile_name(value: str) -> str:
    """Validate a name before using it as a profile directory."""
    if (
        not value
        or len(value) > 64
        or value != value.strip()
        or value.endswith(".")
    ):
        raise ValueError("Invalid profile name")
    if re.search(r'[<>:"/\\|?*\x00-\x1f\x7f]', value):
        raise ValueError("Profile name contains invalid characters")
    if re.fullmatch(
        r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", value.split(".", 1)[0].upper()
    ):
        raise ValueError("Reserved profile name")
    return value


@dataclass
class Profile:
    name: str
    proxy_id: UUID | None = None
    os_type: str = "windows"
    # None = follow the proxy's exit IP (Camoufox geoip); set to pin a value.
    timezone: str | None = None
    locale: str | None = None
    engine: str = "camoufox"
    id: UUID = field(default_factory=uuid4)
    tags: list[str] = field(default_factory=list)
    last_launched_at: datetime | None = None
    storage_key: str | None = None
    browser_status: SessionStatus = "stopped"
    current_session_id: UUID | None = None

    def __post_init__(self) -> None:
        """Check that the profile can use a directory under the data root."""
        validate_profile_name(self.name)
        self.storage_key = validate_profile_name(
            self.storage_key if self.storage_key is not None else str(self.id)
        )

    def to_dict(self) -> dict:
        """Return the fields used for profile storage."""
        fields = asdict(self)
        del fields["id"]
        del fields["tags"]
        del fields["last_launched_at"]
        del fields["browser_status"]
        del fields["current_session_id"]
        return fields

    def browser_payload(self) -> dict:
        """Send launch settings without database identifiers."""
        fields = self.to_dict()
        del fields["proxy_id"]
        return fields
