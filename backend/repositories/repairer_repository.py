from __future__ import annotations

import csv
import logging
from html.parser import HTMLParser
from pathlib import Path

from domain.repairer import Repairer
from domain.enums import RepairerStatus

logger = logging.getLogger(__name__)


class _HTMLTextExtractor(HTMLParser):

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text_parts: list[str] = []
        self._ignored_content_depth = 0

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        if tag in {"script", "style"}:
            self._ignored_content_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"} and self._ignored_content_depth:
            self._ignored_content_depth -= 1

    def handle_data(self, data: str) -> None:
        if not self._ignored_content_depth:
            self.text_parts.append(data)


class RepairerRepository:
    """
    Loads repairers.csv into memory.

    Responsible only for

    - CSV parsing
    - validation
    - cleaning
    - duplicate detection
    - coordinate correction

    No business logic belongs here.
    """

    def __init__(self, csv_path: Path):
        self.csv_path = csv_path
        self._repairers: list[Repairer] = []
        self.load()

    def load(self) -> None:
        self._repairers.clear()
        seen_ids: set[str] = set()
        with self.csv_path.open(
            newline="",
            encoding="utf-8",
        ) as csv_file:
            reader = csv.DictReader(csv_file)
            for row in reader:
                repairer = self._parse_row(row)
                if repairer is None:
                    continue
                if repairer.repairer_id in seen_ids:
                    logger.warning(
                        "Duplicate repairer_id '%s' ignored.",
                        repairer.repairer_id,
                    )
                    continue
                seen_ids.add(repairer.repairer_id)
                self._repairers.append(repairer)

        logger.info(
            "Loaded %s repairers.",
            len(self._repairers),
        )

    def get_all(self) -> list[Repairer]:
        return self._repairers.copy()

    def get_by_id(
        self,
        repairer_id: str,
    ) -> Repairer | None:
        for repairer in self._repairers:
            if repairer.repairer_id == repairer_id:
                return repairer

        return None

    def get_by_zone(
        self,
        zone_id: str,
    ) -> list[Repairer]:
        return [
            repairer
            for repairer in self._repairers
            if zone_id in repairer.zone_ids
        ]

    def _parse_row(
        self,
        row: dict[str, str],
    ) -> Repairer | None:
        try:
            repairer_id = row["repairer_id"].strip()
            name = self._clean_text(row["name"])
            zone_ids = self._parse_zone_ids(
                row["zone_ids"]
            )
            latitude, longitude = self._parse_coordinates(
                row["latitude"],
                row["longitude"],
            )
            status = self._parse_status(
                row["status"]
            )
            weekly_capacity = int(
                row["weekly_capacity"]
            )
            if weekly_capacity < 0:
                raise ValueError(
                    "Weekly capacity cannot be negative."
                )
            phone = self._clean_text(
                row["phone"]
            )
            return Repairer(
                repairer_id=repairer_id,
                name=name,
                zone_ids=zone_ids,
                latitude=latitude,
                longitude=longitude,
                status=status,
                weekly_capacity=weekly_capacity,
                phone=phone,
            )
        except Exception as exc:
            logger.warning(
                "Skipping repairer row %s (%s)",
                row,
                exc,
            )
            return None

    @staticmethod
    def _clean_text(
        value: str,
    ) -> str:
        parser = _HTMLTextExtractor()
        parser.feed(value)
        parser.close()
        return " ".join("".join(parser.text_parts).split())

    @staticmethod
    def _parse_status(value: str) -> RepairerStatus:
        normalized = value.strip().upper()
        try:
            return RepairerStatus(normalized)
        except ValueError:
            raise ValueError(
                f"Unknown repairer status: {value}"
            )

    @staticmethod
    def _parse_zone_ids(
        value: str,
    ) -> list[str]:

        return [
            zone.strip().upper()
            for zone in value.split("|")
            if zone.strip()
        ]

    @staticmethod
    def _parse_coordinates(
        latitude: str,
        longitude: str,
    ) -> tuple[float, float]:

        if not latitude or not longitude:
            raise ValueError(
                "Missing coordinates."
            )

        lat = float(latitude)

        lon = float(longitude)

        #
        # Swapped coordinates
        #
        if abs(lat) > 90 and abs(lon) <= 90:

            lat, lon = lon, lat

        #
        # NZ latitudes are south
        #
        if lat > 0:

            lat *= -1

        #
        # Final validation
        #
        if not (-90 <= lat <= 90):
            raise ValueError(
                "Invalid latitude."
            )

        if not (-180 <= lon <= 180):
            raise ValueError(
                "Invalid longitude."
            )

        return lat, lon
