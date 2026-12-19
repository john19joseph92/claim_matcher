from pydantic import BaseModel


class AddressSearchResult(BaseModel):
    """
    Single autocomplete result.
    """

    address_id: int
    address: str
    latitude: float
    longitude: float


class AddressSearchResponse(BaseModel):

    results: list[AddressSearchResult]
