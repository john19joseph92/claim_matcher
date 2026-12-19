from pydantic import BaseModel, Field

from schemas.address_response import (
    AddressResponse,
)
from schemas.location_response import (
    LocationResponse,
)
from schemas.zone_response import (
    ZoneResponse,
)
from schemas.repairer_response import (
    RepairerResponse,
)


class LocateResponse(BaseModel):

    request_id: str = Field(alias="requestId")
    address: AddressResponse
    location: LocationResponse
    zone: ZoneResponse
    repairers: list[RepairerResponse]

    model_config = {
        "populate_by_name": True
    }
