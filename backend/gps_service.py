
import math


def validate_coordinates(latitude, longitude):
    """
    Validates GPS latitude and longitude.
    """

    if not -90 <= latitude <= 90:
        raise ValueError("Invalid latitude.")

    if not -180 <= longitude <= 180:
        raise ValueError("Invalid longitude.")

    return True


def calculate_distance_meters(
    latitude1,
    longitude1,
    latitude2,
    longitude2
):
    """
    Calculates the geographic distance between
    two GPS coordinates using the Haversine formula.
    Returns meters.
    """

    earth_radius = 6371000

    lat1 = math.radians(latitude1)
    lat2 = math.radians(latitude2)

    delta_lat = math.radians(
        latitude2 - latitude1
    )

    delta_lon = math.radians(
        longitude2 - longitude1
    )

    a = (
        math.sin(delta_lat / 2) ** 2
        +
        math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    return earth_radius * c
