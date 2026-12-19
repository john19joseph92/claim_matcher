from dataclasses import dataclass

from domain.repairer import Repairer


@dataclass(slots=True, frozen=True)
class RankedRepairer:

    repairer: Repairer
    distance_km: float
