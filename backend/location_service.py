
from data_loader import park_locations

from gps_service import (
    validate_coordinates,
    calculate_distance_meters
)


def identify_area(
    park,
    latitude,
    longitude,
    max_distance_m=1200
):
    """
    Identifies the closest registered park area.

    Returns the closest area and its distance.
    Returns None if no reference point is close enough.
    """

    validate_coordinates(latitude, longitude)

    locations = park_locations[
        park_locations["park"].astype(str).str.upper()
        == str(park).strip().upper()
    ]

    if locations.empty:
        return None

    best_match = None
    shortest_distance = float("inf")

    for _, row in locations.iterrows():

        distance = calculate_distance_meters(
            latitude,
            longitude,
            float(row["latitude"]),
            float(row["longitude"])
        )

        if distance < shortest_distance:

            shortest_distance = distance

            best_match = {
                "park": park,
                "area": row["area"],
                "distance_meters": round(distance, 1)
            }

    if shortest_distance > max_distance_m:
        return None

    return best_match
