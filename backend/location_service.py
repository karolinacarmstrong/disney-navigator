
import json
from functools import lru_cache
from pathlib import Path

from shapely.geometry import Point, shape
from shapely.ops import nearest_points
from area_registry import normalize_area

from gps_service import (
    validate_coordinates,
    calculate_distance_meters
)


ROOT = Path(__file__).parent.parent
DATA_FOLDER = ROOT / "data"


PARK_FILES = {
    "AK": "areas_AK.geojson",
    "ANIMAL KINGDOM": "areas_AK.geojson",

    "EPCOT": "areas_EPCOT.geojson",

    "HS": "areas_HS.geojson",
    "HOLLYWOOD STUDIOS": "areas_HS.geojson",

    "MK": "areas_MK.geojson",
    "MAGIC KINGDOM": "areas_MK.geojson"
}


@lru_cache(maxsize=4)
def load_park_areas(park_code):
    """
    Loads and caches the GeoJSON polygons for a park.
    """

    filename = PARK_FILES.get(park_code)

    if filename is None:
        return []

    file_path = DATA_FOLDER / filename

    with open(file_path, encoding="utf-8-sig") as file:
        data = json.load(file)

    areas = []

    for feature in data.get("features", []):

        geometry_data = feature.get("geometry")

        if not geometry_data:
            continue

        geometry = shape(geometry_data)

        if geometry.is_empty or not geometry.is_valid:
            continue

        areas.append({
            "name": feature["properties"]["Name"],
            "geometry": geometry
        })

    # Local theater footprint and 5 m access margin; do not alias all Dinoland.
    if park_code in ("AK", "ANIMAL KINGDOM"):
        with (DATA_FOLDER / "theater_area.geojson").open(encoding="utf-8") as f:
            theater = shape(json.load(f)["geometry"])
        for area in areas:
            if area["name"] == "Dinoland U.S.A.":
                area["geometry"] = area["geometry"].difference(theater)
        areas.append({"name": "Theater in the Wild", "geometry": theater})

    return areas


def get_boundary_distance(point, geometry):
    """
    Calculates the distance in meters from a GPS point
    to the nearest polygon boundary.
    """

    nearest = nearest_points(
        point,
        geometry.boundary
    )[1]

    return calculate_distance_meters(
        point.y,
        point.x,
        nearest.y,
        nearest.x
    )


def identify_area(
    park,
    latitude,
    longitude,
    max_distance_m=1200
):
    """
    Identifies a park area using GeoJSON polygons.

    Returns the park, area and GPS coordinates.

    Returns None if the point is outside all registered areas
    or if an overlap cannot be resolved confidently.
    """

    validate_coordinates(latitude, longitude)

    park_code = str(park).strip().upper()

    areas = load_park_areas(park_code)

    if not areas:
        return None

    point = Point(longitude, latitude)

    matches = []

    for area in areas:

        geometry = area["geometry"]

        if geometry.covers(point):

            boundary_distance = get_boundary_distance(
                point,
                geometry
            )

            matches.append({
                "area": area["name"],
                "boundary_distance_m": boundary_distance
            })

    if not matches:
        return None

    if len(matches) == 1:
        selected = matches[0]

    else:
        matches.sort(
            key=lambda item: item["boundary_distance_m"],
            reverse=True
        )

        best = matches[0]
        second = matches[1]

        # Avoid arbitrary decisions when two areas
        # have practically identical boundary distances.
        if (
            best["boundary_distance_m"]
            - second["boundary_distance_m"]
        ) < 0.5:
            return None

        selected = best

    canonical_id = normalize_area(
    park_code,
    selected["area"]
    )

    return {
        "park": park,
        "area": selected["area"],
        "area_id": canonical_id,
        "distance_meters": round(
            selected["boundary_distance_m"],
            1
        )
    }