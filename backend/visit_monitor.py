import math
from datetime import datetime, timezone, timedelta

from data_loader import attractions
from visit_state import get_connection
from area_graph import get_walking_time
from recommendation import find_wait_data, is_completed
from notification_engine import notification_engine


MAX_LOCATION_AGE_MINUTES = 15


def get_active_visits():
    """Return visits eligible for notification evaluation."""

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT user_id
            FROM visit_state
            WHERE active = 1
              AND notifications_enabled = 1
              AND latitude IS NOT NULL
              AND longitude IS NOT NULL
              AND location_updated_at IS NOT NULL
        """).fetchall()

    from visit_state import get_visit

    return [
        get_visit(row[0])
        for row in rows
    ]


def location_is_recent(visit, now=None):

    if now is None:
        now = datetime.now(timezone.utc)

    timestamp = visit.get("location_updated_at")

    if not timestamp:
        return False

    try:
        updated = datetime.fromisoformat(
            timestamp.replace("Z", "+00:00")
        )

        if updated.tzinfo is None:
            updated = updated.replace(tzinfo=timezone.utc)

        age = now - updated

        return (
            timedelta(0)
            <= age
            <= timedelta(minutes=MAX_LOCATION_AGE_MINUTES)
        )

    except (ValueError, TypeError, AttributeError):
        return False


def build_visit_opportunities(visit, waits):
    """
    Match ride updates against one visitor's
    location, progress and priorities.
    """

    park = visit["park"]
    area = visit["area"]
    completed = ([item["name"] for item in visit["completed_activities"]
                  if item["park"] == park]
                 if "completed_activities" in visit else visit["completed"])

    park_rides = attractions[
        (attractions["park"] == park)
        & (attractions["type"] == "ride")
    ]

    opportunities = []

    for _, ride in park_rides.iterrows():

        name = ride["name"]

        if is_completed(name, completed):
            continue

        wait_data = find_wait_data(name, waits)

        if wait_data is None:
            continue

        if wait_data.get("open") is not True:
            continue

        if not wait_data.get("new_observation"):
            continue

        walking = get_walking_time(
            park,
            area,
            ride["area"]
        )

        if walking is None or walking > 15:
            continue

        try:
            current_wait = float(wait_data["wait_time"])
            previous_wait = float(wait_data["previous_wait"])
            wait_drop = float(wait_data["wait_drop"])
        except (TypeError, ValueError, KeyError):
            continue

        if not all(
            math.isfinite(value)
            for value in (current_wait, previous_wait, wait_drop)
        ):
            continue

        opportunities.append({
            "name": name,
            "park": park,
            "area": ride["area"],
            "priority": int(ride["priority"]),
            "walking_minutes": walking,
            "current_wait": current_wait,
            "previous_wait": previous_wait,
            "wait_drop": wait_drop,
            "last_updated": wait_data.get("last_updated"),
            "new_observation": True
        })

    return opportunities


def evaluate_visits(park_waits, now=None):
    """
    Evaluate all active visits using already-fetched
    Queue-Times data. Does not call the external API.
    """

    if now is None:
        now = datetime.now(timezone.utc)

    results = {}

    for visit in get_active_visits():

        if not location_is_recent(visit, now):
            continue

        park = visit["park"]
        waits = park_waits.get(park)

        if not waits:
            continue

        opportunities = build_visit_opportunities(
            visit,
            waits
        )

        notifications = notification_engine.evaluate_queue_drops(
            opportunities=opportunities,
            user_id=visit["user_id"],
            current_time=now
        )

        results[visit["user_id"]] = {
            "park": park,
            "opportunities_evaluated": len(opportunities),
            "notifications": notifications
        }

    return results