import csv

from repositories.repairer_repository import RepairerRepository


def test_load_removes_html_and_script_content_from_repairer_name(tmp_path):
    csv_path = tmp_path / "repairers.csv"
    with csv_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=[
                "repairer_id",
                "name",
                "zone_ids",
                "latitude",
                "longitude",
                "status",
                "weekly_capacity",
                "phone",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "repairer_id": "R014",
                "name": (
                    "Westgate <b>Collision</b> "
                    "<img src=x onerror=alert(1)>"
                    "<script>alert(1)</script>"
                ),
                "zone_ids": "WST",
                "latitude": "-36.8170",
                "longitude": "174.6070",
                "status": "ACTIVE",
                "weekly_capacity": "12",
                "phone": "+64 9 000 0114",
            }
        )

    repository = RepairerRepository(csv_path)

    repairer = repository.get_by_id("R014")
    assert repairer is not None
    assert repairer.name == "Westgate Collision"


def test_load_skips_negative_weekly_capacity(tmp_path):
    csv_path = tmp_path / "repairers.csv"
    with csv_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=[
                "repairer_id",
                "name",
                "zone_ids",
                "latitude",
                "longitude",
                "status",
                "weekly_capacity",
                "phone",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "repairer_id": "R026",
                "name": "Invalid Capacity Repairer",
                "zone_ids": "NS",
                "latitude": "-36.8",
                "longitude": "174.7",
                "status": "ACTIVE",
                "weekly_capacity": "-1",
                "phone": "+64 9 000 0126",
            }
        )

    repository = RepairerRepository(csv_path)

    assert repository.get_all() == []
