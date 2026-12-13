from urllib.parse import urlsplit

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AuthSettings(BaseSettings):
    """Load credentials and the independent HTTP and WebSocket origin lists."""

    model_config = SettingsConfigDict(
        env_prefix="CHRYSALIS_",
        env_file=".env",
        extra="ignore",
        hide_input_in_errors=True,
        frozen=True,
    )

    auth_username: str
    auth_password_hash: SecretStr
    auth_jwt_secret: SecretStr
    auth_web_host: str = ""
    cors_origins: tuple[str, ...] = ("http://localhost:3000",)
    ws_origins: tuple[str, ...] = (
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8080",
    )
    ws_internal_host: str = ""
    ws_loopback_host: str = ""
    public_origin: str = ""

    @field_validator("public_origin")
    @classmethod
    def validate_public_origin(cls, origin: str) -> str:
        """Require a canonical HTTPS origin for remote viewer access."""
        if origin:
            cls.validate_origins((origin,))
            parsed = urlsplit(origin)
            if parsed.scheme != "https" or parsed.port == 443:
                raise ValueError("use a canonical https:// origin")
        return origin

    @field_validator("cors_origins", "ws_origins")
    @classmethod
    def validate_origins(cls, origins: tuple[str, ...]) -> tuple[str, ...]:
        """Require exact HTTP origins in browser serialization format."""
        for origin in origins:
            url = urlsplit(origin)
            if (
                url.scheme not in {"http", "https"}
                or not url.hostname
                or url.username is not None
                or origin != f"{url.scheme}://{url.netloc}"
                or "*" in origin
                or origin != origin.lower()
            ):
                raise ValueError("use exact lowercase HTTP or HTTPS origins")
            _ = url.port
        return origins
