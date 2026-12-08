from pydantic import BaseModel

from ..runtime.launcher import LaunchStatus


class BrowserStatusResponse(BaseModel):
    status: LaunchStatus
