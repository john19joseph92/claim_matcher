from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Address:
    """ Model format """

    address_id: int
    full_address: str
    suburb: str
    city: str
    territorial_authority: str
    latitude: float
    longitude: float


@dataclass(slots=True, frozen=True)
class AddressSuggestion:
    """ Response format """

    address_id: int
    full_address: str


@dataclass(slots=True, frozen=True)
class AddressMatch:
    """Confirmed exact address match."""

    address_id: int
    input: str
    matched: str
    confidence: float
    latitude: float
    longitude: float
