import requests
from datetime import datetime, timezone

from queue_history import save_wait, get_previous_wait


PARK_IDS = {
    "EPCOT": 5,
    "MK": 6,
    "HS": 7,
    "AK": 8
}


def classify_freshness(value, now=None):
    now = now or datetime.now(timezone.utc)
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            return "unknown"
        age = (now - stamp).total_seconds()
    except (AttributeError, TypeError, ValueError, OverflowError):
        return "unknown"
    if age < -120:
        return "unknown"
    if age <= 600:
        return "fresh"
    if age <= 1200:
        return "stale"
    return "expired"


def get_wait_times(park, record_history=False):

    park = park.upper()
    park_id = PARK_IDS.get(park)

    if park_id is None:
        return {}

    url = (
        f"https://queue-times.com/parks/"
        f"{park_id}/queue_times.json"
    )

    try:
        response = requests.get(
            url,
            timeout=15
        )

        response.raise_for_status()
        data = response.json()

        waits = {}
        now = datetime.now(timezone.utc)

        def process_ride(ride, area):

            name = ride["name"]
            wait = ride.get("wait_time")
            is_open = ride.get("is_open")
            last_updated = ride.get("last_updated")

            freshness = classify_freshness(last_updated, now)
            if freshness in ("expired", "unknown"):
                wait = None
                is_open = None

            previous = None
            wait_drop = None
            new_observation = False

            if record_history and freshness == "fresh" and isinstance(is_open, bool):

                previous = get_previous_wait(
                    park,
                    name
                )

                new_observation = save_wait(
                    park=park,
                    attraction=name,
                    wait_time=wait,
                    is_open=bool(is_open),
                    observed_at=datetime.now(
                        timezone.utc
                    ).isoformat(),
                    source_updated_at=last_updated
                )

                if (
                    new_observation
                    and previous is not None
                    and wait is not None
                    and is_open is True
                ):
                    wait_drop = (
                        previous["wait_time"] - float(wait)
                    )

            ride_data = {
                "wait_time": wait,
                "open": is_open,
                "area": area,
                "last_updated": last_updated,
                "freshness": freshness
            }

            if record_history:

                ride_data["previous_wait"] = (
                    previous["wait_time"]
                    if new_observation and previous
                    else None
                )

                ride_data["wait_drop"] = (
                    wait_drop
                    if new_observation
                    else None
                )

                ride_data["new_observation"] = (
                    new_observation
                )

            waits[name] = ride_data

        # Attractions inside lands
        for land in data.get("lands", []):

            for ride in land.get("rides", []):

                process_ride(
                    ride,
                    land.get("name")
                )

        # Attractions outside lands
        for ride in data.get("rides", []):

            process_ride(
                ride,
                "Other"
            )

        return waits

    except requests.RequestException as error:

        print(
            f"Queue-Times API error: {error}"
        )

        return {}

    except (ValueError, KeyError, TypeError) as error:

        print(
            f"Queue-Times processing error: {error}"
        )

        return {}