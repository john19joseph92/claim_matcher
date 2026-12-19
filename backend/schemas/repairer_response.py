from pydantic import BaseModel, Field


class RepairerResponse(BaseModel):

    id: str = Field(
        description="Repairer identifier"
    )

    name: str

    distance_km: float = Field(
        alias="distanceKm",
        ge=0,
    )

    model_config = {
        "populate_by_name": True
    }
