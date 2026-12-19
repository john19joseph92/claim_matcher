from __future__ import annotations

import uuid

from schemas.locate_response import LocateResponse
from schemas.address_response import AddressResponse
from schemas.location_response import LocationResponse
from schemas.zone_response import (
    ZoneResponse,
    ZoneStatus,
)
from schemas.repairer_response import RepairerResponse

from services.address_service import AddressService
from services.zone_service import ZoneService
from services.repairer_service import RepairerService


class ClaimLocationService:

    def __init__(
        self,
        address_service: AddressService,
        zone_service: ZoneService,
        repairer_service: RepairerService,
    ):
        self.address_service = address_service
        self.zone_service = zone_service
        self.repairer_service = repairer_service

    def locate(
        self,
        address: str,
    ) -> LocateResponse:
        request_id = str(uuid.uuid4())
        address_result = (
            self.address_service.search_exact(
                address
            )
        )

        if address_result is None:
            return self._address_not_found_response(
                request_id,
                address,
            )

        location = (
            address_result.latitude,
            address_result.longitude,
        )

        zone_result = (
            self.zone_service.find_zone(
                latitude=location[0],
                longitude=location[1],
            )
        )

        return self._build_response(
            request_id=request_id,
            address_result=address_result,
            zone_status=zone_result[0],
            zone=zone_result[1],
        )

    def _build_response(
        self,
        request_id,
        address_result,
        zone_status,
        zone,
    ):
        repairers = []
        if zone_status == "MATCHED":
            ranked = (
                self.repairer_service
                .recommend_repairers(
                    zone_id=zone.zone_id,
                    latitude=address_result.latitude,
                    longitude=address_result.longitude,
                )
            )

            repairers = [
                RepairerResponse(
                    id=item.repairer.repairer_id,
                    name=item.repairer.name,
                    distance_km=item.distance_km,
                )
                for item in ranked
            ]

        return LocateResponse(
            request_id=request_id,
            address=AddressResponse(
                input=address_result.input,
                matched=address_result.matched,
                confidence=address_result.confidence,
            ),
            location=LocationResponse(
                lat=address_result.latitude,
                lon=address_result.longitude,
            ),
            zone=self._map_zone(
                zone_status,
                zone,
            ),
            repairers=repairers,
        )

    def _map_zone(
        self,
        status,
        zone,
    ):
        if status == "OUTSIDE":
            return ZoneResponse(
                status=ZoneStatus.OUTSIDE
            )

        if status == "MANUAL_REFERRAL" or zone is None:
            return ZoneResponse(
                status=ZoneStatus.MANUAL_REFERRAL
            )

        return ZoneResponse(
            status=ZoneStatus.MATCHED,
            id=zone.zone_id,
            name=zone.name,
        )

    def _address_not_found_response(
        self,
        request_id: str,
        address: str,
    ):
        return LocateResponse(
            request_id=request_id,
            address=AddressResponse(
                input=address,
                matched=None,
                confidence=0,
            ),
            location=LocationResponse(
                lat=0,
                lon=0,
            ),
            zone=ZoneResponse(
                status=ZoneStatus.MANUAL_REFERRAL
            ),
            repairers=[],
        )

    def manual_referral_response(
        self,
        request_id,
        address_result,
    ):
        return LocateResponse(
            request_id=request_id,
            address=AddressResponse(
                input=address_result.input,
                matched=address_result.matched,
                confidence=address_result.confidence,
            ),
            location=LocationResponse(
                lat=address_result.latitude,
                lon=address_result.longitude,
            ),
            zone=ZoneResponse(
                status=ZoneStatus.MANUAL_REFERRAL
            ),
            repairers=[],
        )
