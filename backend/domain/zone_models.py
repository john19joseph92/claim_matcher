from dataclasses import dataclass
from datetime import date

from shapely.geometry.base import BaseGeometry


@dataclass(slots=True, frozen=True)
class Zone:

    zone_id: str
    name: str
    priority: int
    active: bool
    valid_from: date
    valid_to: date | None
    geometry: BaseGeometry
