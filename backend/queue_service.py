import requests
from copy import deepcopy
from threading import Lock
from time import monotonic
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


def _fetch_wait_times(park):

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
            timeout=5
        )

        response.raise_for_status()
        data = response.json()

        if not isinstance(data, dict):
            return {}

        def records(value):
            return value if isinstance(value, list) else []

        waits = {}

        def process_ride(ride, area):

            if not isinstance(ride, dict):
                return
            name = ride.get("name")
            if not isinstance(name, str) or not name.strip():
                return
            name = name.strip()
            wait = ride.get("wait_time")
            is_open = ride.get("is_open")
            last_updated = ride.get("last_updated")

            if type(wait) is not int or wait < 0:
                wait = None
            if type(is_open) is not bool:
                is_open = None

            ride_data = {
                "wait_time": wait,
                "open": is_open,
                "area": area,
                "last_updated": last_updated,
            }

            waits[name] = ride_data

        # Attractions inside lands
        for land in records(data.get("lands")):

            if not isinstance(land, dict):
                continue

            for ride in records(land.get("rides")):

                process_ride(
                    ride,
                    land.get("name")
                )

        # Attractions outside lands
        for ride in records(data.get("rides")):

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

CACHE_TTL = 60
_cache = {}
_last_attempt = {}
_locks = {park: Lock() for park in PARK_IDS}


def get_wait_times(park, record_history=False):
    park = park.upper()
    if park not in PARK_IDS:
        return {}

    with _locks[park]:
        now_tick = monotonic()
        if park not in _last_attempt or now_tick - _last_attempt[park] >= CACHE_TTL:
            fetched = _fetch_wait_times(park)
            _last_attempt[park] = monotonic()
            if fetched:
                _cache[park] = fetched

        waits = deepcopy(_cache.get(park, {}))
        now = datetime.now(timezone.utc)
        for name, ride in waits.items():
            freshness = classify_freshness(ride["last_updated"], now)
            ride["freshness"] = freshness
            if freshness in ("expired", "unknown"):
                ride["wait_time"] = None
                ride["open"] = None
            if not record_history:
                continue
            wait = ride["wait_time"]
            is_open = ride["open"]
            previous = None
            new_observation = False
            if freshness == "fresh" and type(is_open) is bool and (wait is not None or is_open is False):
                previous = get_previous_wait(park, name)
                new_observation = save_wait(
                    park=park, attraction=name, wait_time=wait,
                    is_open=is_open, observed_at=now.isoformat(),
                    source_updated_at=ride["last_updated"],
                )
            ride["new_observation"] = new_observation
            ride["previous_wait"] = previous["wait_time"] if new_observation and previous else None
            ride["wait_drop"] = (
                previous["wait_time"] - float(wait)
                if new_observation and previous is not None and wait is not None and is_open is True
                else None
            )
        return waits
