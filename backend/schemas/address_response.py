from pydantic import BaseModel, Field


class AddressResponse(BaseModel):

    input: str = Field(
        description="Original user input"
    )

    matched: str | None = Field(
        default=None,
        description="Matched address returned by geocoder",
    )

    confidence: float = Field(
        ge=0,
        le=1,
        description="Geocoding confidence score",
    )
