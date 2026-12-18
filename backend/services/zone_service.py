from datetime import datetime
from zoneinfo import ZoneInfo

from shapely.geometry import Point

from repositories.zone_repository import ZoneRepository
from domain.zone_models import Zone


class ZoneService:

    def __init__(
        self,
        repository: ZoneRepository,
    ) -> None:

        self._repository = repository

    @staticmethod
    def _today():
        """ Get todays New Zeland date"""

        return (
            datetime.now(
                ZoneInfo(
                    "Pacific/Auckland"
                )
            ).date()
        )

    def _valid_zones(
        self,
    ) -> list[Zone]:
        """ Get all valid active zones """

        today = self._today()
        zones = []
        for zone in self._repository.zones:

            if not zone.active:
                continue

            if zone.valid_from > today:
                continue

            if (
                zone.valid_to
                and zone.valid_to < today
            ):
                continue

            zones.append(zone)

        return zones
