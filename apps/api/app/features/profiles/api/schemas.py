from datetime import datetime
from typing import Annotated, Literal
from urllib.parse import urlparse
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)
from pydantic.json_schema import SkipJsonSchema

from ....shared.proxy import normalize_proxy, parse_proxy
from ..model import validate_profile_name
from .enums import LOCALES_BY_CODE, ProfileLocale, ProfileTimezone

TagName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=64,
        pattern=r"^[^\x00-\x1f\x7f]+$",
    ),
]


class ProfileTags(BaseModel):
    tags: list[TagName]


class CreateProfile(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    name: str
    proxy: str | None = None
    os_type: Literal["windows", "macos", "linux"] = "windows"
    timezone: ProfileTimezone | None = None
    locale: ProfileLocale | None = None
    tags: list[TagName] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def safe_name(cls, value: str) -> str:
        """Validate a name before using it as a profile directory."""
        return validate_profile_name(value)

    @field_validator("proxy")
    @classmethod
    def valid_proxy(cls, value: str | None) -> str | None:
        """Require a proxy host, a supported scheme and a valid port."""
        if not value:
            return None
        normalized = normalize_proxy(value)
        proxy = parse_proxy(normalized)
        url = urlparse(proxy["server"]) if proxy else None
        if not url or url.scheme not in {"http", "https", "socks4", "socks5"}:
            raise ValueError("Invalid proxy URL")
        if (
            not url.hostname
            or not url.port
            or any(char.isspace() for char in normalized)
        ):
            raise ValueError("Proxy requires a hostname and a port")
        return normalized

    @field_validator("timezone", mode="before")
    @classmethod
    def valid_timezone(cls, value: str | None) -> ProfileTimezone | None:
        """Convert an IANA timezone or report an invalid selection."""
        if value is None or value == "":
            return None
        try:
            return ProfileTimezone(value)
        except ValueError as error:
            raise ValueError("Unknown timezone") from error

    @field_validator("locale", mode="before")
    @classmethod
    def valid_locale(cls, value: str | None) -> ProfileLocale | None:
        """Accept supported locale codes regardless of letter case."""
        if value is None or value == "":
            return None
        if isinstance(value, str) and value.casefold() in LOCALES_BY_CODE:
            return LOCALES_BY_CODE[value.casefold()]
        raise ValueError("Unknown locale")


class UpdateProfile(CreateProfile):
    """Validate profile fields provided in a partial update."""

    model_config = ConfigDict(extra="forbid")

    name: str | SkipJsonSchema[None] = None


class ProfileResponse(BaseModel):
    id: UUID
    name: str
    os_type: str
    timezone: str | None
    locale: str | None
    engine: str
    has_proxy: bool
    tags: list[str]
    last_launched_at: datetime | None
