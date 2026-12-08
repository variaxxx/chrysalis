from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Load and validate Chrysalis API settings."""

    model_config = SettingsConfigDict(
        env_prefix="CHRYSALIS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    state_dir: Path = Path(".chrysalis")
    headless: bool | Literal["virtual"] = False
    restore_tabs: bool = True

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
        """Normalize text before validating boolean and virtual display modes."""
        return value.strip().lower() if isinstance(value, str) else value
