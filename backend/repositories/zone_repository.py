import json
from datetime import date
from pathlib import Path

from shapely.geometry import shape

from domain.zone_models import Zone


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
            geometry = shape(
                feature["geometry"]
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
