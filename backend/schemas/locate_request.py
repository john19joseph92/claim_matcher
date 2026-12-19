from pydantic import BaseModel, Field


class LocateRequest(BaseModel):
    """
    Request payload for claim location lookup.
    """

    address: str = Field(
        ...,
        min_length=5,
        max_length=255,
        description="New Zealand street address",
    )
