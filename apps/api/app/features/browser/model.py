from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

SessionStatus = Literal[
    "starting", "running", "stopping", "stopped", "failed", "interrupted"
]
EndReason = Literal[
    "user_stop",
    "browser_closed",
    "start_failed",
    "worker_spawn_failed",
    "proxy_unreachable",
    "display_unavailable",
    "process_crashed",
    "api_shutdown",
    "api_restart",
]
StopReason = Literal["user_stop", "api_shutdown"]

ACTIVE_SESSION_STATUSES = ("starting", "running", "stopping")


@dataclass(frozen=True)
class BrowserSession:
    """Represent one persisted attempt to run a browser profile."""

    id: UUID
    profile_id: UUID
    profile_name: str
    status: SessionStatus
    requested_at: datetime
    started_at: datetime | None
    ended_at: datetime | None
    end_reason: EndReason | None
    exit_code: int | None
