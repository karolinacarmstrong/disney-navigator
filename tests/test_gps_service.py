import pytest

from gps_service import (
    validate_coordinates,
    calculate_distance_meters
)


@pytest.mark.parametrize(
    "latitude, longitude",
    [
        (0, 0),
        (28.417, -81.581),
        (90, 180),
        (-90, -180),
    ]
)
def test_valid_coordinates(latitude, longitude):
    assert validate_coordinates(latitude, longitude) is True


@pytest.mark.parametrize(
    "latitude",
    [91, -91, float("nan"), float("inf"), float("-inf")]
)
def test_invalid_latitude(latitude):
    with pytest.raises(ValueError):
        validate_coordinates(latitude, 0)


@pytest.mark.parametrize(
    "longitude",
    [181, -181, float("nan"), float("inf"), float("-inf")]
)
def test_invalid_longitude(longitude):
    with pytest.raises(ValueError):
        validate_coordinates(0, longitude)


@pytest.mark.parametrize(
    "latitude, longitude",
    [
        (None, 0),
        (0, None),
        ("28.417", -81.581),
        (28.417, "-81.581"),
    ]
)
def test_invalid_coordinate_types(latitude, longitude):
    with pytest.raises(TypeError):
        validate_coordinates(latitude, longitude)


def test_distance_between_identical_points():
    distance = calculate_distance_meters(
        28.417,
        -81.581,
        28.417,
        -81.581
    )

    assert distance == pytest.approx(0)


def test_distance_one_degree_longitude_at_equator():
    distance = calculate_distance_meters(
        0,
        0,
        0,
        1
    )

    assert distance == pytest.approx(111194.9, abs=1)


def test_distance_is_symmetric():
    distance_forward = calculate_distance_meters(
        28.417,
        -81.581,
        28.418,
        -81.582
    )

    distance_backward = calculate_distance_meters(
        28.418,
        -81.582,
        28.417,
        -81.581
    )

    assert distance_forward == pytest.approx(distance_backward)


def test_distance_is_positive():
    distance = calculate_distance_meters(
        28.417,
        -81.581,
        28.418,
        -81.582
    )

    assert distance > 0
