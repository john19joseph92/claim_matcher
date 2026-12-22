import pytest

from utils.geo import haversine_distance


def test_distance_between_identical_coordinates_is_zero():
    assert haversine_distance(-36.8485, 174.7633, -36.8485, 174.7633) == 0


def test_haversine_distance_is_symmetric():
    forward = haversine_distance(-36.8485, 174.7633, -37.0, 175.0)
    reverse = haversine_distance(-37.0, 175.0, -36.8485, 174.7633)

    assert forward == pytest.approx(reverse)


def test_one_degree_of_latitude_is_about_111_kilometres():
    assert haversine_distance(0, 0, 1, 0) == pytest.approx(111.195, abs=0.01)
