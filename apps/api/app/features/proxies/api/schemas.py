from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

from ..model import ProxyConfig, ProxyName, ProxyProtocol
from ..repositories.models import ProxyRecord


class CreateProxy(ProxyConfig):
    name: ProxyName


class UpdateProxy(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    name: ProxyName | None = None
    protocol: ProxyProtocol | None = None
    host: str | None = None
    port: int | None = Field(default=None, ge=1, le=65535)
    username: str | None = None
    password: SecretStr | None = None
    user_id: str | None = None

    @field_validator("name", "protocol", "host", "port")
    @classmethod
    def require_non_null(cls, value: object) -> object:
        """Allow omission but refuse clearing required settings."""
        if value is None:
            raise ValueError("This setting cannot be cleared")
        return value


class ProxyResponse(BaseModel):
    id: UUID
    name: str
    protocol: ProxyProtocol
    host: str
    port: int
    username: str | None
    user_id: str | None
    has_password: bool

    @classmethod
    def from_record(cls, record: ProxyRecord) -> "ProxyResponse":
        """Return the configuration without its password."""
        return cls(
            id=record.id,
            name=record.name,
            protocol=record.protocol,
            host=record.host,
            port=record.port,
            username=record.username,
            user_id=record.user_id,
            has_password=record.password is not None,
        )
