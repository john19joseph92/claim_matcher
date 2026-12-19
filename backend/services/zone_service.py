from datetime import datetime
from zoneinfo import ZoneInfo

from shapely.geometry import Polygon
from shapely.geometry import Point
from shapely.geometry import MultiPolygon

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

    def _matching_zones(
        self,
        point: Point,
    ) -> list[Zone]:
        """ Get all zones that match the given point """

        matches = []
        for zone in self._valid_zones():
            if zone.geometry.covers(
                point
            ):
                matches.append(zone)

        return matches

    @staticmethod
    def _choose_zone(
        zones: list[Zone],
    ) -> Zone | None:
        """ Choose the best zone from a list of zones based on priority and zone_id """

        if not zones:
            return None

        zones.sort(
            key=lambda zone: (
                zone.priority,
                zone.zone_id,
            )
        )

        return zones[0]

    def _inside_hole(
        self,
        point: Point,
    ) -> bool:
        """ Check if the point is inside a hole or interior ring of any valid zone """

        for zone in self._valid_zones():
            geometry = zone.geometry
            polygons = (
                list(geometry.geoms)
                if isinstance(geometry, MultiPolygon)
                else [geometry]
            )
            for polygon in polygons:
                if not isinstance(polygon, Polygon):
                    continue
                for interior in polygon.interiors:
                    hole = Polygon(interior)
                    if hole.covers(point):
                        return True

        return False

    def find_zone(
        self,
        latitude: float,
        longitude: float,
    ) -> tuple[str, Zone | None]:
        """ Find the zone for the given latitude and longitude """

        point = Point(
            longitude,
            latitude,
        )
        zones = self._matching_zones(
            point
        )

        if zones:
            return (
                "MATCHED",
                self._choose_zone(
                    zones
                ),
            )

        if self._inside_hole(
            point
        ):
            return (
                "MANUAL_REFERRAL",
                None,
            )

        return (
            "OUTSIDE",
            None,
        )
