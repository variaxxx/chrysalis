from pathlib import Path
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, field_serializer

from ....core.config import BrowserSettings
from ...profiles.model import validate_profile_name
from ...proxies.model import ProxyConfig

BROWSER_STARTED = "BROWSER_STARTED"
DISPLAY_UNAVAILABLE = "BROWSER_ERROR:display_unavailable"
PROXY_UNREACHABLE = "BROWSER_ERROR:proxy_unreachable"


class WorkerProfile(BaseModel):
    """Contain only the profile fields required to launch a browser."""

    model_config = ConfigDict(from_attributes=True)

    name: str
    storage_key: Annotated[str, AfterValidator(validate_profile_name)]
    os_type: str
    timezone: str | None
    locale: str | None


class WorkerLaunchRequest(BaseModel):
    """Describe the launch request sent over the private worker pipe."""

    profile: WorkerProfile
    proxy: ProxyConfig | None
    settings: BrowserSettings
    profile_directory: Path
    xvnc_directory: Path | None

    @field_serializer("proxy")
    def serialize_proxy(self, proxy: ProxyConfig | None) -> dict | None:
        """Include the proxy password for the worker connection."""
        return proxy.worker_payload() if proxy is not None else None
