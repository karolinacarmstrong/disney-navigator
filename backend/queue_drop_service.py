from data_loader import attractions
from queue_service import get_wait_times
from area_graph import get_walking_time
from recommendation import (
    find_wait_data,
    is_completed
)


def find_queue_drops(
    park,
    area,
    completed,
    max_walking=15
):
    """
    Finds significant queue changes using
    persisted Queue-Times observations.
    """

    waits = get_wait_times(
        park,
        record_history=True
    )

    park_attractions = attractions[
        (attractions["park"] == park)
        &
        (attractions["type"] == "ride")
    ]

    results = []

    for _, item in park_attractions.iterrows():

        name = item["name"]

        if is_completed(name, completed):
            continue

        wait_data = find_wait_data(
            name,
            waits
        )

        if wait_data is None:
            continue

        if wait_data.get("open") is not True:
            continue

        if not wait_data.get("new_observation"):
            continue

        walking = get_walking_time(
            park,
            area,
            item["area"]
        )

        if walking is None or walking > max_walking:
            continue

        results.append({
            "name": name,
            "park": park,
            "area": item["area"],
            "priority": int(item["priority"]),
            "walking_minutes": walking,
            "current_wait": wait_data.get("wait_time"),
            "previous_wait": wait_data.get("previous_wait"),
            "wait_drop": wait_data.get("wait_drop"),
            "last_updated": wait_data.get("last_updated"),
            "new_observation": wait_data.get(
                "new_observation"
            )
        })

    return results