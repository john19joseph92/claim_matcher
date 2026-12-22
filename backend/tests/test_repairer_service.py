from domain.enums import RepairerStatus
from domain.repairer import Repairer
from services.repairer_service import RepairerService


def _repairer(
    repairer_id,
    latitude,
    longitude,
    weekly_capacity,
    status=RepairerStatus.ACTIVE,
):
    return Repairer(
        repairer_id=repairer_id,
        name=repairer_id,
        zone_ids=["NS"],
        latitude=latitude,
        longitude=longitude,
        status=status,
        weekly_capacity=weekly_capacity,
        phone="",
    )


class FakeRepairerRepository:
    def __init__(self, repairers):
        self.repairers = repairers
        self.queried_zones = []

    def get_by_zone(self, zone_id):
        self.queried_zones.append(zone_id)
        return [repairer for repairer in self.repairers if zone_id in repairer.zone_ids]


def test_filters_suspended_repairers_and_ranks_by_distance_then_capacity():
    repository = FakeRepairerRepository(
        [
            _repairer("NEAR_LOW", 0, 0.01, 4),
            _repairer("NEAR_HIGH", 0, 0.01, 12),
            _repairer("FAR", 0, 0.02, 30),
            _repairer(
                "SUSPENDED",
                0,
                0,
                100,
                status=RepairerStatus.SUSPENDED,
            ),
            Repairer(
                repairer_id="OTHER_ZONE",
                name="Other zone",
                zone_ids=["WST"],
                latitude=0,
                longitude=0,
                status=RepairerStatus.ACTIVE,
                weekly_capacity=100,
                phone="",
            ),
        ]
    )
    service = RepairerService(repository)

    ranked = service.rank_repairers("NS", 0, 0)

    assert [item.repairer.repairer_id for item in ranked] == [
        "NEAR_HIGH",
        "NEAR_LOW",
        "FAR",
    ]
    assert ranked[0].distance_km > 0
    assert repository.queried_zones == ["NS"]


def test_recommendations_respect_limit_and_closest_returns_first():
    repository = FakeRepairerRepository(
        [
            _repairer("R1", 0, 0.01, 5),
            _repairer("R2", 0, 0.02, 10),
            _repairer("R3", 0, 0.03, 15),
            _repairer("R4", 0, 0.04, 20),
        ]
    )
    service = RepairerService(repository)

    recommendations = service.recommend_repairers("NS", 0, 0, limit=2)
    closest = service.closest_repairer("NS", 0, 0)

    assert [item.repairer.repairer_id for item in recommendations] == ["R1", "R2"]
    assert closest is not None
    assert closest.repairer.repairer_id == "R1"


def test_closest_repairer_returns_none_when_no_repairers_are_eligible():
    service = RepairerService(
        FakeRepairerRepository(
            [
                _repairer(
                    "SUSPENDED",
                    0,
                    0,
                    5,
                    status=RepairerStatus.SUSPENDED,
                )
            ]
        )
    )

    assert service.closest_repairer("NS", 0, 0) is None
