from pathlib import Path
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PostgresDsn,
    Secret,
    field_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

HeadlessMode = bool | Literal["virtual", "xvnc"]


class BrowserSettings(BaseModel):
    """Carry the launch settings to the browser worker."""

    model_config = ConfigDict(frozen=True)

    state_dir: Path
    headless: HeadlessMode
    restore_tabs: bool
    xvnc_max_sessions: int = Field(default=2, ge=1)

    def profile_directory(self, storage_key: str) -> Path:
        """Return the directory used by a browser profile."""
        return self.state_dir / "browser-data" / storage_key


class Settings(BaseSettings):
    """Load the application configuration from environment and dotenv."""

    model_config = SettingsConfigDict(
        env_prefix="CHRYSALIS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )

    state_dir: Path = Path(".chrysalis")
    headless: HeadlessMode = False
    restore_tabs: bool = True
    xvnc_max_sessions: int = Field(default=2, ge=1)
    database_url: Secret[PostgresDsn] = Field(exclude=True)

    @field_validator("state_dir", mode="before")
    @classmethod
    def resolve_state_dir(cls, value: str | Path) -> Path:
        """Resolve the storage directory against the API working directory."""
        if not str(value).strip():
            raise ValueError("state_dir must not be empty")
        try:
            path = Path(value).expanduser().resolve()
        except (OSError, RuntimeError) as error:
            raise ValueError("state_dir could not be resolved") from error
        if path.exists() and not path.is_dir():
            raise ValueError("state_dir must point to a directory")
        return path

    @field_validator("headless", "restore_tabs", mode="before")
    @classmethod
    def normalize_mode(cls, value: object) -> object:
        """Normalize text before validating display and boolean settings."""
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("database_url")
    @classmethod
    def validate_database_url(
        cls, value: Secret[PostgresDsn]
    ) -> Secret[PostgresDsn]:
        """Require a PostgreSQL connection URL accepted by libpq."""
        if value.get_secret_value().scheme not in {"postgres", "postgresql"}:
            raise ValueError("use a postgres:// or postgresql:// URL")
        return value

    @property
    def browser(self) -> BrowserSettings:
        """Return the configuration sent to the browser worker."""
        return BrowserSettings(
            state_dir=self.state_dir,
            headless=self.headless,
            restore_tabs=self.restore_tabs,
            xvnc_max_sessions=self.xvnc_max_sessions,
        )
