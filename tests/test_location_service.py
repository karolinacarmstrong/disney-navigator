import pytest

import json

import location_service
from location_service import (
    load_park_areas,
    identify_area,
    get_boundary_distance,
)

from shapely.geometry import Point, box


PARKS = {
    "MK": 7,
    "AK": 6,
    "EPCOT": 17,
    "HS": 8,
}


@pytest.mark.parametrize("park, expected_count", PARKS.items())
def test_load_park_areas(park, expected_count):
    areas = load_park_areas(park)

    assert len(areas) == expected_count

    for area in areas:
        assert area["name"]
        assert not area["geometry"].is_empty
        assert area["geometry"].is_valid


def test_total_park_areas():
    total = sum(
        len(load_park_areas(park))
        for park in PARKS
    )

    assert total == 38


def test_identify_all_park_areas():
    total_tested = 0

    for park in PARKS:
        areas = load_park_areas(park)

        for area in areas:
            point = area["geometry"].representative_point()

            result = identify_area(
                park,
                point.y,
                point.x
            )

            assert result is not None, (
                f"Could not identify {area['name']} in {park}"
            )

            assert result["area"] == area["name"]
            assert result["park"] == park
            assert result["distance_meters"] >= 0

            total_tested += 1

    assert total_tested == 38


@pytest.mark.parametrize(
    "park, alias",
    [
        ("AK", "ANIMAL KINGDOM"),
        ("HS", "HOLLYWOOD STUDIOS"),
        ("MK", "MAGIC KINGDOM"),
    ]
)
def test_park_aliases(park, alias):
    areas_code = load_park_areas(park)
    areas_alias = load_park_areas(alias)

    assert len(areas_code) == len(areas_alias)

    assert [
        area["name"] for area in areas_code
    ] == [
        area["name"] for area in areas_alias
    ]


def test_unknown_park_returns_empty_list():
    assert load_park_areas("UNKNOWN PARK") == []


def test_unknown_park_returns_none():
    result = identify_area(
        "UNKNOWN PARK",
        28.417,
        -81.581
    )

    assert result is None


@pytest.mark.parametrize(
    "park",
    ["MK", "AK", "EPCOT", "HS"]
)
def test_outside_point_returns_none(park):
    result = identify_area(
        park,
        28.5380,
        -81.3790
    )

    assert result is None


@pytest.mark.parametrize(
    "latitude, longitude, exception",
    [
        (91, 0, ValueError),
        (-91, 0, ValueError),
        (0, 181, ValueError),
        (0, -181, ValueError),
        (None, 0, TypeError),
        (0, None, TypeError),
    ]
)
def test_invalid_coordinates(
    latitude,
    longitude,
    exception
):
    with pytest.raises(exception):
        identify_area(
            "MK",
            latitude,
            longitude
        )


def test_boundary_distance_is_zero_for_boundary_point():
    geometry = box(0, 0, 1, 1)
    point = Point(0, 0.5)

    distance = get_boundary_distance(
        point,
        geometry
    )

    assert distance == pytest.approx(0, abs=0.001)


def test_overlapping_areas_with_equal_distance_return_none(
    monkeypatch
):
    geometry = box(-1, -1, 1, 1)

    monkeypatch.setattr(
        location_service,
        "load_park_areas",
        lambda park: [
            {"name": "Area A", "geometry": geometry},
            {"name": "Area B", "geometry": geometry},
        ]
    )

    result = identify_area(
        "TEST",
        0,
        0
    )

    assert result is None


def test_overlapping_areas_select_area_with_greater_boundary_distance(
    monkeypatch
):
    geometry_a = box(-1, -1, 1, 1)
    geometry_b = box(-2, -2, 2, 2)

    monkeypatch.setattr(
        location_service,
        "load_park_areas",
        lambda park: [
            {"name": "Area A", "geometry": geometry_a},
            {"name": "Area B", "geometry": geometry_b},
        ]
    )

    monkeypatch.setattr(
        location_service,
        "get_boundary_distance",
        lambda point, polygon: (
            10 if polygon is geometry_a else 5
        )
    )

    result = identify_area(
        "TEST",
        0,
        0
    )

    assert result is not None
    assert result["area"] == "Area A"
    assert result["distance_meters"] == 10

def test_load_park_areas_skips_missing_empty_and_invalid_geometries(
    tmp_path,
    monkeypatch
):
    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {},
                "geometry": None
            },
            {
                "type": "Feature",
                "properties": {},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": []
                }
            },
            {
                "type": "Feature",
                "properties": {},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [0, 0],
                            [1, 1],
                            [1, 0],
                            [0, 1],
                            [0, 0]
                        ]
                    ]
                }
            },
            {
                "type": "Feature",
                "properties": {"Name": "Valid Area"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [0, 0],
                            [0, 1],
                            [1, 1],
                            [1, 0],
                            [0, 0]
                        ]
                    ]
                }
            }
        ]
    }

    file_path = tmp_path / "test.geojson"
    file_path.write_text(json.dumps(geojson), encoding="utf-8")

    monkeypatch.setattr(
        location_service,
        "DATA_FOLDER",
        tmp_path
    )

    monkeypatch.setitem(
        location_service.PARK_FILES,
        "TEST",
        "test.geojson"
    )

    load_park_areas.cache_clear()

    try:
        areas = load_park_areas("TEST")

        assert len(areas) == 1
        assert areas[0]["name"] == "Valid Area"
        assert areas[0]["geometry"].is_valid
        assert not areas[0]["geometry"].is_empty

    finally:
        load_park_areas.cache_clear()