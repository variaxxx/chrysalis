import re
from ipaddress import ip_address
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    StringConstraints,
    field_validator,
    model_validator,
)

ProxyProtocol = Literal[
    "http", "https", "socks4", "socks4a", "socks5", "socks5h"
]
ProxyName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=128,
        pattern=r"^[^\x00-\x1f\x7f]+$",
    ),
]


class ProxyConfig(BaseModel):
    """Describe an upstream proxy with separate credentials."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    protocol: ProxyProtocol
    host: str
    port: int = Field(ge=1, le=65535)
    username: str | None = None
    password: SecretStr | None = None
    user_id: str | None = None

    @field_validator("host")
    @classmethod
    def validate_host(cls, value: str) -> str:
        """Normalize an IP or DNS hostname without accepting URL components."""
        value = value.strip()
        candidate = (
            value[1:-1]
            if value.startswith("[") and value.endswith("]")
            else value
        )
        try:
            return str(ip_address(candidate))
        except ValueError:
            pass
        try:
            hostname = value.encode("idna").decode("ascii").lower()
        except UnicodeError as error:
            raise ValueError("Invalid proxy hostname") from error
        labels = hostname.removesuffix(".").split(".")
        if len(hostname) > 253 or not all(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
            for label in labels
        ):
            raise ValueError("Invalid proxy hostname")
        return hostname

    @field_validator("username", "user_id")
    @classmethod
    def validate_identifier(cls, value: str | None) -> str | None:
        """Reject control characters in credentials."""
        if value is not None and not re.fullmatch(r"[^\x00-\x1f\x7f]+", value):
            raise ValueError("Invalid proxy identifier")
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: SecretStr | None) -> SecretStr | None:
        """Reject null bytes that cannot be stored in PostgreSQL text."""
        if value is not None and "\x00" in value.get_secret_value():
            raise ValueError("Invalid proxy password")
        return value

    @model_validator(mode="after")
    def validate_credentials(self) -> "ProxyConfig":
        """Require the credentials appropriate to the selected protocol."""
        if self.protocol in {"socks4", "socks4a"}:
            if self.username is not None or self.password is not None:
                raise ValueError("SOCKS4 accepts user_id only")
        elif self.user_id is not None:
            raise ValueError("user_id is supported only by SOCKS4")
        if self.protocol in {"http", "https"} and ":" in (self.username or ""):
            raise ValueError("HTTP proxy usernames cannot include a colon")
        if self.password is not None and self.username is None:
            raise ValueError("Password requires a username")
        if self.protocol in {"socks5", "socks5h"} and any(
            len(value.encode("utf-8")) > 255
            for value in (self.username or "", self.password_value or "")
        ):
            raise ValueError("SOCKS5 credentials are limited to 255 bytes")
        return self

    @property
    def password_value(self) -> str | None:
        """Unwrap the password when storing or connecting to the proxy."""
        return (
            self.password.get_secret_value()
            if self.password is not None
            else None
        )

    @property
    def address(self) -> str:
        """Format the host and port for use in URLs."""
        host = f"[{self.host}]" if ":" in self.host else self.host
        return f"{host}:{self.port}"

    def worker_payload(self) -> dict:
        """Serialize connection details for the private worker pipe."""
        return {
            **self.model_dump(exclude={"password"}),
            "password": self.password_value,
        }
