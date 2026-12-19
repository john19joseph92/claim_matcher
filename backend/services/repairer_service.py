from domain.ranked_repairer import RankedRepairer
from domain.enums import RepairerStatus
from repositories.repairer_repository import RepairerRepository
from utils.geo import haversine_distance


class RepairerService:

    def __init__(
        self,
        repository: RepairerRepository,
    ):

        self._repository = repository

    def calculate_distance(
        self,
        latitude: float,
        longitude: float,
        repairer_latitude: float,
        repairer_longitude: float,
    ) -> float:
        return haversine_distance(
            latitude,
            longitude,
            repairer_latitude,
            repairer_longitude,
        )

    def get_eligible_repairers(
        self,
        zone_id: str,
    ):
        return [
            repairer
            for repairer in self._repository.get_by_zone(
                zone_id
            )
            if repairer.status == RepairerStatus.ACTIVE
        ]

    def rank_repairers(
        self,
        zone_id: str,
        latitude: float,
        longitude: float,
    ) -> list[RankedRepairer]:
        ranked = []
        repairers = self.get_eligible_repairers(
            zone_id
        )
        for repairer in repairers:
            distance = self.calculate_distance(
                latitude,
                longitude,
                repairer.latitude,
                repairer.longitude,
            )
            ranked.append(
                RankedRepairer(
                    repairer=repairer,
                    distance_km=distance,
                )
            )
        ranked.sort(
            key=lambda item: (
                round(item.distance_km, 6),
                -item.repairer.weekly_capacity,
            )
        )
        return ranked

    def recommend_repairers(
        self,
        zone_id: str,
        latitude: float,
        longitude: float,
        limit: int = 3,
    ) -> list[RankedRepairer]:
        ranked = self.rank_repairers(
            zone_id,
            latitude,
            longitude,
        )
        return ranked[:limit]

    def closest_repairer(
        self,
        zone_id: str,
        latitude: float,
        longitude: float,
    ):
        repairers = self.recommend_repairers(
            zone_id,
            latitude,
            longitude,
            limit=1,
        )
        if not repairers:
            return None
        return repairers[0]
