from enum import StrEnum

from pydantic import BaseModel


class ZoneStatus(StrEnum):

    MATCHED = "MATCHED"
    OUTSIDE = "OUTSIDE"
    MANUAL_REFERRAL = "MANUAL_REFERRAL"


class ZoneResponse(BaseModel):

    status: ZoneStatus
    id: str | None = None
    name: str | None = None
