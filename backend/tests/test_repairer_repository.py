import csv

from repositories.repairer_repository import RepairerRepository


FIELDNAMES = [
    "repairer_id",
    "name",
    "zone_ids",
    "latitude",
    "longitude",
    "status",
    "weekly_capacity",
    "phone",
]


def _row(repairer_id, **overrides):
    row = {
        "repairer_id": repairer_id,
        "name": "Test Repairer",
        "zone_ids": "NS",
        "latitude": "-36.8",
        "longitude": "174.7",
        "status": "ACTIVE",
        "weekly_capacity": "5",
        "phone": "+64 9 000 0000",
    }
    row.update(overrides)
    return row


def _write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def test_load_removes_html_and_script_content_from_repairer_name(tmp_path):
    csv_path = tmp_path / "repairers.csv"
    _write_rows(
        csv_path,
        [
            _row(
                "R014",
                name=(
                    "Westgate <b>Collision</b> "
                    "<img src=x onerror=alert(1)>"
                    "<script>alert(1)</script>"
                ),
                zone_ids="WST",
                latitude="-36.8170",
                longitude="174.6070",
                weekly_capacity="12",
            )
        ],
    )

    repository = RepairerRepository(csv_path)

    repairer = repository.get_by_id("R014")
    assert repairer is not None
    assert repairer.name == "Westgate Collision"


def test_load_skips_negative_weekly_capacity(tmp_path):
    csv_path = tmp_path / "repairers.csv"
    _write_rows(
        csv_path,
        [_row("R026", weekly_capacity="-1")],
    )

    repository = RepairerRepository(csv_path)

    assert repository.get_all() == []


def test_normalizes_coordinates_and_status(tmp_path):
    csv_path = tmp_path / "repairers.csv"
    _write_rows(
        csv_path,
        [
            _row(
                "POSITIVE_LAT",
                latitude="36.8530",
                longitude="174.7450",
                status=" active ",
            ),
            _row(
                "SWAPPED",
                latitude="174.8450",
                longitude="-36.9700",
            ),
        ],
    )

    repairers = RepairerRepository(csv_path).get_all()

    assert [(row.latitude, row.longitude) for row in repairers] == [
        (-36.853, 174.745),
        (-36.97, 174.845),
    ]
    assert [row.status.value for row in repairers] == ["ACTIVE", "ACTIVE"]


def test_skips_rows_with_missing_or_invalid_fields(tmp_path):
    csv_path = tmp_path / "repairers.csv"
    _write_rows(
        csv_path,
        [
            _row("MISSING_COORDS", latitude="", longitude=""),
            _row("BAD_STATUS", status="UNKNOWN"),
            _row("BAD_CAPACITY", weekly_capacity="many"),
            _row("BAD_LATITUDE", latitude="-91"),
            _row("BAD_LONGITUDE", longitude="181"),
        ],
    )

    assert RepairerRepository(csv_path).get_all() == []


def test_ignores_duplicate_ids_after_first_occurrence(tmp_path, caplog):
    csv_path = tmp_path / "repairers.csv"
    _write_rows(
        csv_path,
        [
            _row("DUPLICATE", name="First", weekly_capacity="5"),
            _row("DUPLICATE", name="Second", weekly_capacity="10"),
        ],
    )

    repairers = RepairerRepository(csv_path).get_all()

    assert len(repairers) == 1
    assert repairers[0].name == "First"
    assert "Duplicate repairer_id 'DUPLICATE' ignored." in caplog.text
