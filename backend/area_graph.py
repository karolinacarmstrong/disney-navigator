from data_loader import area_connections


from data_loader import area_connections


def get_walking_time(
        park,
        current_area,
        target_area
):

    if current_area == target_area:
        return 0

    row = area_connections[
        (area_connections["park"] == park)
        &
        (area_connections["from_area"] == current_area)
        &
        (area_connections["to_area"] == target_area)
    ]

    if len(row) == 0:
        return 999

    return int(
        row.iloc[0]["walking_minutes"]
    )