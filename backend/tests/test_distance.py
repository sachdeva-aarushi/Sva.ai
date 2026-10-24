import pytest
from app.algorithms.distance import haversine_distance_km


def test_haversine_distance_same_point():
    # Same point should have 0 distance
    dist = haversine_distance_km(28.6315, 77.2167, 28.6315, 77.2167)
    assert dist == 0.0


def test_haversine_distance_known_coordinates():
    # Connaught Place (28.6315, 77.2167) to India Gate (28.6129, 77.2295) is approx 2.4 - 2.5 km
    dist = haversine_distance_km(28.6315, 77.2167, 28.6129, 77.2295)
    assert 2.0 <= dist <= 3.0


def test_haversine_distance_with_none_coordinates():
    # Missing coordinates must return infinity
    assert haversine_distance_km(None, 77.2167, 28.6315, 77.2167) == float("inf")
    assert haversine_distance_km(28.6315, None, 28.6315, 77.2167) == float("inf")
    assert haversine_distance_km(28.6315, 77.2167, None, None) == float("inf")


def test_haversine_symmetry():
    p1 = (28.6315, 77.2167)
    p2 = (28.5355, 77.3910)
    d1 = haversine_distance_km(p1[0], p1[1], p2[0], p2[1])
    d2 = haversine_distance_km(p2[0], p2[1], p1[0], p1[1])
    assert d1 == d2
