from datetime import date
from types import SimpleNamespace

from shapely.geometry import MultiPolygon, Polygon

from domain.zone_models import Zone
from services.zone_service import ZoneService


def _zone(
    zone_id,
    geometry,
    *,
    active=True,
    priority=1,
    valid_from=date(2024, 1, 1),
    valid_to=None,
):
    return Zone(
        zone_id=zone_id,
        name=zone_id,
        priority=priority,
        active=active,
        valid_from=valid_from,
        valid_to=valid_to,
        geometry=geometry,
    )


def _service(zones, monkeypatch, today=date(2025, 1, 1)):
    service = ZoneService(SimpleNamespace(zones=zones))
    monkeypatch.setattr(
        ZoneService,
        "_today",
        staticmethod(lambda: today),
    )
    return service


def test_valid_zones_require_active_and_current_dates(monkeypatch):
    zones = [
        _zone("CURRENT", Polygon([(0, 0), (2, 0), (2, 2), (0, 2)])),
        _zone(
            "ENDS_TODAY",
            Polygon([(0, 0), (2, 0), (2, 2), (0, 2)]),
            valid_to=date(2025, 1, 1),
        ),
        _zone(
            "FUTURE",
            Polygon([(0, 0), (2, 0), (2, 2), (0, 2)]),
            valid_from=date(2025, 1, 2),
        ),
        _zone(
            "EXPIRED",
            Polygon([(0, 0), (2, 0), (2, 2), (0, 2)]),
            valid_to=date(2024, 12, 31),
        ),
        _zone(
            "INACTIVE",
            Polygon([(0, 0), (2, 0), (2, 2), (0, 2)]),
            active=False,
        ),
    ]

    valid = _service(zones, monkeypatch)._valid_zones()

    assert [zone.zone_id for zone in valid] == ["CURRENT", "ENDS_TODAY"]


def test_matching_zone_uses_priority_then_zone_id(monkeypatch):
    geometry = Polygon([(0, 0), (2, 0), (2, 2), (0, 2)])
    zones = [
        _zone("Z", geometry, priority=1),
        _zone("B", geometry, priority=1),
        _zone("A", geometry, priority=2),
    ]

    status, zone = _service(zones, monkeypatch).find_zone(1, 1)

    assert status == "MATCHED"
    assert zone is not None
    assert zone.zone_id == "B"


def test_polygon_boundary_is_included(monkeypatch):
    zone = _zone(
        "EDGE",
        Polygon([(0, 0), (2, 0), (2, 2), (0, 2)]),
    )

    status, matched = _service([zone], monkeypatch).find_zone(0, 1)

    assert status == "MATCHED"
    assert matched == zone


def test_point_inside_polygon_hole_requires_manual_referral(monkeypatch):
    polygon = Polygon(
        [(0, 0), (10, 0), (10, 10), (0, 10)],
        holes=[[(4, 4), (6, 4), (6, 6), (4, 6)]],
    )
    zone = _zone("CENTRAL", polygon)

    status, matched = _service([zone], monkeypatch).find_zone(5, 5)

    assert status == "MANUAL_REFERRAL"
    assert matched is None


def test_multipolygon_matches_each_disjoint_part(monkeypatch):
    multi = MultiPolygon(
        [
            Polygon([(0, 0), (2, 0), (2, 2), (0, 2)]),
            Polygon([(20, 20), (22, 20), (22, 22), (20, 22)]),
        ]
    )
    zone = _zone("ISLANDS", multi)

    status, matched = _service([zone], monkeypatch).find_zone(21, 21)

    assert status == "MATCHED"
    assert matched == zone


def test_point_outside_all_zones_returns_outside(monkeypatch):
    zone = _zone(
        "CENTRAL",
        Polygon([(0, 0), (2, 0), (2, 2), (0, 2)]),
    )

    status, matched = _service([zone], monkeypatch).find_zone(10, 10)

    assert status == "OUTSIDE"
    assert matched is None
