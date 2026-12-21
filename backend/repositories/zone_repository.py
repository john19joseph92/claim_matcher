import json
import logging
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Any

from shapely.geometry import shape

from domain.zone_models import Zone

logger = logging.getLogger(__name__)


class ZoneRepository:

    def __init__(
        self,
        geojson_path: Path,
    ) -> None:

        self._zones = self._load(geojson_path)


    @property
    def zones(
        self,
    ) -> list[Zone]:

        return self._zones

    def _load(
        self,
        path: Path,
    ) -> list[Zone]:

        with open(
            path,
            encoding="utf-8",
        ) as file:
            geojson = json.load(file)

        zones: list[Zone] = []
        for feature in geojson["features"]:
            properties = feature["properties"]
            geometry_data = self._normalize_geometry(
                feature["geometry"],
                properties["zone_id"],
            )
            if not self._has_closed_polygon_rings(geometry_data):
                logger.warning(
                    "Service zone %r ignored because it has an open polygon ring.",
                    properties["zone_id"],
                )
                continue

            geometry = shape(geometry_data)
            if geometry.is_empty or not geometry.is_valid:
                raise ValueError(
                    f"Invalid geometry for service zone "
                    f"{properties['zone_id']!r}"
                )

            zone = Zone(
                zone_id=properties["zone_id"],
                name=properties["name"],
                priority=properties["priority"],
                active=properties["active"],
                valid_from=date.fromisoformat(
                    properties["valid_from"]
                ),
                valid_to=(
                    date.fromisoformat(
                        properties["valid_to"]
                    )
                    if properties["valid_to"]
                    else None
                ),
                geometry=geometry,
            )
            zones.append(zone)

        return zones

    @classmethod
    def _normalize_geometry(
        cls,
        geometry: dict[str, Any],
        zone_id: str,
    ) -> dict[str, Any]:

        coordinates = geometry["coordinates"]
        positions = list(cls._coordinate_positions(coordinates))
        coordinates_in_range = all(
            -180 <= position[0] <= 180
            and -90 <= position[1] <= 90
            for position in positions
        )
        swapped_coordinates_in_range = all(
            -180 <= position[1] <= 180
            and -90 <= position[0] <= 90
            for position in positions
        )

        if not coordinates_in_range:
            if swapped_coordinates_in_range:
                coordinates = cls._swap_coordinate_axes(coordinates)
            else:
                raise ValueError(
                    f"Coordinates out of longitude/latitude range for "
                    f"service zone {zone_id!r}"
                )

        return {
            **geometry,
            "coordinates": coordinates,
        }

    @staticmethod
    def _has_closed_polygon_rings(
        geometry: dict[str, Any],
    ) -> bool:
        geometry_type = geometry["type"]
        coordinates = geometry["coordinates"]

        if geometry_type == "Polygon":
            rings = coordinates
        elif geometry_type == "MultiPolygon":
            rings = [
                ring
                for polygon in coordinates
                for ring in polygon
            ]
        else:
            return True

        return all(
            ring and ring[0] == ring[-1]
            for ring in rings
        )

    @classmethod
    def _coordinate_positions(
        cls,
        coordinates: Any,
    ) -> Iterator[list[int | float]]:
        if (
            isinstance(coordinates, list)
            and coordinates
            and isinstance(coordinates[0], (int, float))
        ):
            yield coordinates
            return

        for item in coordinates:
            yield from cls._coordinate_positions(item)

    @classmethod
    def _swap_coordinate_axes(
        cls,
        coordinates: Any,
    ) -> Any:
        if (
            isinstance(coordinates, list)
            and coordinates
            and isinstance(coordinates[0], (int, float))
        ):
            return [
                coordinates[1],
                coordinates[0],
                *coordinates[2:],
            ]

        return [
            cls._swap_coordinate_axes(item)
            for item in coordinates
        ]
