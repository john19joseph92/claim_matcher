import json

import pytest

from repositories.zone_repository import ZoneRepository


def _feature(zone_id, coordinates):
    return {
        "type": "Feature",
        "properties": {
            "zone_id": zone_id,
            "name": zone_id,
            "priority": 1,
            "active": True,
            "valid_from": "2024-01-01",
            "valid_to": None,
        },
        "geometry": {
            "type": "Polygon",
            "coordinates": [coordinates],
        },
    }


def _load_zones(tmp_path, features):
    path = tmp_path / "service_zones.geojson"
    path.write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "features": features,
            }
        ),
        encoding="utf-8",
    )
    return ZoneRepository(path).zones


def test_load_swaps_out_of_range_axes_and_ignores_open_rings(tmp_path):
    south_zone = _feature(
        "ZONE_A",
        [
            [-36.95, 174.74],
            [-36.91, 174.86],
            [-36.97, 174.92],
            [-37.06, 174.92],
            [-37.08, 174.8],
            [-37.02, 174.72],
            [-36.95, 174.74],
        ],
    )
    open_zone = _feature(
        "ZONE_B",
        [
            [174.84, -36.87],
            [174.96, -36.86],
            [174.97, -36.95],
            [175.0, -36.9],
            [174.92, -36.965],
            [174.86, -36.93],
        ],
    )
    normal_zone = _feature(
        "ZONE_NORMAL",
        [
            [174.5, -36.8],
            [174.6, -36.8],
            [174.6, -36.9],
            [174.5, -36.9],
            [174.5, -36.8],
        ],
    )

    zones = _load_zones(
        tmp_path,
        [south_zone, open_zone, normal_zone],
    )

    assert len(zones) == 2
    assert zones[0].zone_id == "ZONE_A"
    assert zones[0].geometry.bounds == (174.72, -37.08, 174.92, -36.91)
    assert zones[0].geometry.is_valid
    assert zones[1].geometry.bounds == (174.5, -36.9, 174.6, -36.8)


def test_load_rejects_invalid_polygon_geometry(tmp_path):
    invalid_zone = _feature(
        "BAD",
        [
            [174.7, -36.8],
            [174.8, -36.9],
            [174.7, -36.9],
            [174.8, -36.8],
            [174.7, -36.8],
        ],
    )

    with pytest.raises(ValueError, match="Invalid geometry for service zone 'BAD'"):
        _load_zones(tmp_path, [invalid_zone])


def test_load_swaps_axes_in_multipolygon_coordinates(tmp_path):
    feature = _feature(
        "MULTI",
        [
            [-36.8, 174.6],
            [-36.8, 174.7],
            [-36.9, 174.7],
            [-36.9, 174.6],
            [-36.8, 174.6],
        ],
    )
    feature["geometry"] = {
        "type": "MultiPolygon",
        "coordinates": [[feature["geometry"]["coordinates"][0]]],
    }

    zones = _load_zones(tmp_path, [feature])

    assert len(zones) == 1
    assert zones[0].geometry.geom_type == "MultiPolygon"
    assert zones[0].geometry.bounds == (174.6, -36.9, 174.7, -36.8)


def test_load_skips_polygon_with_open_interior_ring(tmp_path):
    feature = _feature(
        "HOLE",
        [
            [174.5, -36.8],
            [174.6, -36.8],
            [174.6, -36.9],
            [174.5, -36.9],
            [174.5, -36.8],
        ],
    )
    feature["geometry"]["coordinates"].append(
        [
            [174.52, -36.82],
            [174.54, -36.82],
            [174.54, -36.84],
            [174.52, -36.84],
        ]
    )

    assert _load_zones(tmp_path, [feature]) == []


def test_load_rejects_coordinates_outside_both_axis_orders(tmp_path):
    feature = _feature(
        "BAD_COORDINATES",
        [
            [300, 100],
            [301, 100],
            [301, 101],
            [300, 100],
        ],
    )

    with pytest.raises(
        ValueError,
        match="Coordinates out of longitude/latitude range",
    ):
        _load_zones(tmp_path, [feature])
