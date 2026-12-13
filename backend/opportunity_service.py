from data_loader import attractions
from queue_service import get_wait_times
from area_graph import get_walking_time
from recommendation import normalize_name, find_wait_data, is_completed


def opportunity_score(priority, wait, walking):
    """
    Calculates an opportunity score.
    """

    priority_points = {
        1: 40,
        2: 25,
        3: 10
    }.get(int(priority), 0)

    if wait <= 15:
        wait_points = 40
    elif wait <= 25:
        wait_points = 30
    elif wait <= 35:
        wait_points = 20
    elif wait <= 45:
        wait_points = 10
    else:
        wait_points = 0

    if walking <= 5:
        walking_points = 20
    elif walking <= 10:
        walking_points = 15
    elif walking <= 15:
        walking_points = 10
    else:
        walking_points = 0

    return priority_points + wait_points + walking_points


def find_opportunities(
    park,
    area,
    completed,
    max_wait=35,
    max_walking=15
):
    """
    Finds nearby attractions with interesting wait times.
    """

    waits = get_wait_times(park)

    park_attractions = attractions[
        (attractions["park"] == park)
        &
        (attractions["type"] == "ride")
    ]

    opportunities = []

    for _, item in park_attractions.iterrows():

        name = item["name"]

        if is_completed(name, completed):
            continue

        wait_data = find_wait_data(name, waits)

        if wait_data is None:
            continue

        if wait_data.get("freshness", "fresh") != "fresh":
            continue

        if wait_data.get("open") is not True:
            continue

        wait = wait_data.get("wait_time")

        if wait is None:
            continue

        try:
            wait = float(wait)
        except (TypeError, ValueError):
            continue

        if wait < 0 or wait > max_wait:
            continue

        walking = get_walking_time(
            park,
            area,
            item["area"]
        )

        if walking is None:
            continue

        if walking > max_walking:
            continue

        score = opportunity_score(
            item["priority"],
            wait,
            walking
        )

        opportunities.append({
            "name": name,
            "park": park,
            "area": item["area"],
            "priority": int(item["priority"]),
            "current_wait": int(wait),
            "walking_minutes": walking,
            "score": score,
            "reasons": [
                f"Current wait: {int(wait)} minutes",
                f"Walking: {walking} minutes",
                f"Priority {int(item['priority'])}"
            ]
        })

    opportunities.sort(
        key=lambda item: (
            -item["score"],
            item["walking_minutes"],
            item["name"]
        )
    )

    return opportunities