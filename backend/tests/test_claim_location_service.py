from types import SimpleNamespace
from uuid import UUID

import pytest

from domain.enums import RepairerStatus
from domain.models import AddressMatch
from domain.ranked_repairer import RankedRepairer
from domain.repairer import Repairer
from schemas.zone_response import ZoneStatus
from services.claim_location_service import ClaimLocationService


def _address_match():
    return AddressMatch(
        address_id=1,
        input="1 Queen Street, Auckland",
        matched="1 Queen Street, Auckland",
        confidence=1.0,
        latitude=-36.8485,
        longitude=174.7633,
    )


class FakeAddressService:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def search_exact(self, address):
        self.calls.append(address)
        return self.result


class FakeZoneService:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def find_zone(self, latitude, longitude):
        self.calls.append((latitude, longitude))
        return self.result


class FakeRepairerService:
    def __init__(self, ranked=None):
        self.ranked = ranked or []
        self.calls = []

    def recommend_repairers(self, **kwargs):
        self.calls.append(kwargs)
        return self.ranked


def _service(address_result, zone_result, ranked=None):
    address_service = FakeAddressService(address_result)
    zone_service = FakeZoneService(zone_result)
    repairer_service = FakeRepairerService(ranked)
    service = ClaimLocationService(
        address_service,
        zone_service,
        repairer_service,
    )
    return service, address_service, zone_service, repairer_service


def test_unknown_address_returns_manual_referral_without_zone_lookup():
    service, address_service, zone_service, repairer_service = _service(
        None,
        ("MATCHED", SimpleNamespace(zone_id="CEN", name="Central")),
    )

    response = service.locate("Unknown address")

    UUID(response.request_id)
    assert response.address.input == "Unknown address"
    assert response.address.matched is None
    assert response.address.confidence == 0
    assert (response.location.lat, response.location.lon) == (0, 0)
    assert response.zone.status == ZoneStatus.MANUAL_REFERRAL
    assert response.repairers == []
    assert address_service.calls == ["Unknown address"]
    assert zone_service.calls == []
    assert repairer_service.calls == []


def test_matched_address_includes_ranked_repairers():
    address = _address_match()
    zone = SimpleNamespace(zone_id="CEN", name="Central Auckland")
    repairer = Repairer(
        repairer_id="R005",
        name="Queen St Motor Body",
        zone_ids=["CEN"],
        latitude=-36.85,
        longitude=174.76,
        status=RepairerStatus.ACTIVE,
        weekly_capacity=6,
        phone="",
    )
    service, _, zone_service, repairer_service = _service(
        address,
        ("MATCHED", zone),
        [RankedRepairer(repairer, 0.25)],
    )

    response = service.locate(address.input)

    assert response.address.matched == address.matched
    assert (response.location.lat, response.location.lon) == (
        address.latitude,
        address.longitude,
    )
    assert response.zone.status == ZoneStatus.MATCHED
    assert (response.zone.id, response.zone.name) == (
        "CEN",
        "Central Auckland",
    )
    assert response.repairers[0].id == "R005"
    assert response.repairers[0].distance_km == 0.25
    assert zone_service.calls == [(-36.8485, 174.7633)]
    assert repairer_service.calls == [
        {
            "zone_id": "CEN",
            "latitude": -36.8485,
            "longitude": 174.7633,
        }
    ]


@pytest.mark.parametrize(
    ("zone_status", "expected_status"),
    [
        ("OUTSIDE", ZoneStatus.OUTSIDE),
        ("MANUAL_REFERRAL", ZoneStatus.MANUAL_REFERRAL),
    ],
)
def test_nonmatched_zone_does_not_recommend_repairers(
    zone_status,
    expected_status,
):
    address = _address_match()
    service, _, _, repairer_service = _service(
        address,
        (zone_status, None),
    )

    response = service.locate(address.input)

    assert response.zone.status == expected_status
    assert response.zone.id is None
    assert response.repairers == []
    assert repairer_service.calls == []


def test_manual_referral_response_maps_address_and_location():
    service, *_ = _service(None, ("OUTSIDE", None))
    address = _address_match()

    response = service.manual_referral_response("request-123", address)

    assert response.request_id == "request-123"
    assert response.address.matched == address.matched
    assert (response.location.lat, response.location.lon) == (
        address.latitude,
        address.longitude,
    )
    assert response.zone.status == ZoneStatus.MANUAL_REFERRAL
    assert response.repairers == []
