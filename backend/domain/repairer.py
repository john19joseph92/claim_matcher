from dataclasses import dataclass
from domain.enums import RepairerStatus


@dataclass(slots=True, frozen=True)
class Repairer:
    """
    Represents one approved repairer from repairers.csv.
    """

    repairer_id: str
    name: str
    zone_ids: list[str]
    latitude: float
    longitude: float
    status: RepairerStatus
    weekly_capacity: int
    phone: str
