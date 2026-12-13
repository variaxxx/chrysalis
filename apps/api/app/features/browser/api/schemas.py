from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from ..model import EndReason, SessionStatus


class BrowserSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    profile_id: UUID
    profile_name: str
    status: SessionStatus
    requested_at: datetime
    started_at: datetime | None
    ended_at: datetime | None
    end_reason: EndReason | None
    exit_code: int | None


class BrowserStatusResponse(BaseModel):
    status: SessionStatus
    session: BrowserSessionResponse | None
    stream_url: str | None = None
    connection_url: str | None = None


class BrowserSessionPage(BaseModel):
    items: list[BrowserSessionResponse]
    total: int
    limit: int
    offset: int
