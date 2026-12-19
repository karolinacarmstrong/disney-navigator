
import re
import unicodedata
from datetime import datetime, timedelta

import pandas as pd

from data_loader import (
    attractions,
    shows,
    characters,
    visa_experiences,
    availability
)

from queue_service import get_wait_times
from area_graph import get_walking_time
from walking_service import estimate_walk
from scoring import wait_time_score


# ==========================================
# SCORING WEIGHTS
# ==========================================

WEIGHTS = {
    "priority": 0.35,
    "wait": 0.25,
    "walking": 0.40
}


# ==========================================
# NAME NORMALIZATION
# ==========================================

def normalize_name(name):

    if pd.isna(name):
        return ""

    name = str(name).lower()

    name = unicodedata.normalize(
        "NFKD",
        name
    )

    name = "".join(
        char for char in name
        if not unicodedata.combining(char)
    )

    return re.sub(r"[^a-z0-9]", "", name)


# ==========================================
# TIME HELPERS
# ==========================================

def parse_time(value):

    if pd.isna(value):
        return None

    try:
        return datetime.strptime(
            str(value).strip()[:5],
            "%H:%M"
        )
    except (ValueError, TypeError):
        return None


def get_current_time(current_time):

    result = parse_time(current_time)

    if result is None:
        raise ValueError(
            "current_time must use HH:MM format"
        )

    return result


# ==========================================
# PRIORITY SCORE
# ==========================================

def priority_score(priority):

    try:
        priority = int(priority)
    except (TypeError, ValueError):
        return 0

    return {
        1: 100,
        2: 60,
        3: 20
    }.get(priority, 0)


# ==========================================
# WALKING SCORE
# ==========================================

def walking_score(minutes):

    if minutes is None:
        return None

    if minutes == 0:
        return 100
    elif minutes <= 2:
        return 90
    elif minutes <= 5:
        return 75
    elif minutes <= 10:
        return 60
    elif minutes <= 15:
        return 40
    elif minutes <= 20:
        return 20

    return 0


def get_walking_minutes(park, current_area, target_area):

    if current_area == target_area:
        return 0

    result = get_walking_time(
        park,
        current_area,
        target_area
    )

    if result is None or result >= 999:
        return None

    return result


# ==========================================
# EXPERIENCE TYPE SCORE
# ==========================================

def type_score(item_type):

    # Neutral score until user preferences
    # are implemented.

    return 50


# ==========================================
# COMBINED SCORE
# ==========================================

def calculate_score(
    priority,
    wait,
    walking,
    item_type
):

    components = {
        "priority": priority_score(priority),
        "wait": wait,
        "walking": walking_score(walking)
    }

    # Missing expected data earns no points; non-applicable data
    # is excluded from the denominator (only rides use queue time).
    applicable = {
        key: value
        for key, value in components.items()
        if key != "wait" or item_type == "ride"
    }

    total_weight = sum(WEIGHTS[key] for key in applicable)

    if total_weight == 0:
        return 0

    score = sum(
        value * WEIGHTS[key]
        for key, value in applicable.items()
        if value is not None
    ) / total_weight

    return round(score)

def calculate_data_quality(wait, walking, item_type):

    is_ride = item_type == "ride"

    wait_available = wait is not None
    walking_available = walking is not None

    if is_ride:
        available = int(wait_available) + int(walking_available)
        total = 2
    else:
        available = int(walking_available)
        total = 1

    confidence = round(
        available / total * 100
    )

    if confidence == 100:
        level = "high"
    elif confidence >= 50:
        level = "medium"
    else:
        level = "low"

    return {
        "level": level,
        "confidence": confidence,
        "wait_available": wait_available if is_ride else None,
        "walking_available": walking_available
    }

# ==========================================
# COMPLETED EXPERIENCES
# ==========================================

def is_completed(name, completed):

    completed_names = {
        normalize_name(item)
        for item in completed
    }

    return normalize_name(name) in completed_names


# ==========================================
# QUEUE-TIMES MATCHING
# ==========================================

QUEUE_ALIASES = {
    # Existing aliases
    "thetwilightzonetowerofterror": "towerofterror",
    "thetwilightzonetmtowerofterror": "towerofterror",
    "jinglecruise": "junglecruise",
    "livingwiththelandglimmeringgreenhouses": "livingwiththeland",
    "soarinacrossamerica": "soarinaroundtheworld",

    # EPCOT
    "meetbeloveddisneypalsatmickeyfriends": "meetmickeyfriends",
    "disneyandpixarshortfilmfestival": "disneypixarshortfilmfestival",

    # Magic Kingdom
    "meetmickeyattownsquaretheater": "townsquaretheater",

    # Hollywood Studios
    "vacationfunanoriginalanimatedshortwithmickeyminnie": "vacationfun",
    "meetdisneystarsatredcarpetdreams": "meetmickeyandminnieatredcarpetdreams",

    # Animal Kingdom
    "theoasisexhibits": "oasisexhibits",
    "meetfavoritedisneypalsatadventurersoutpost": "adventurersoutpost",
}


def find_wait_data(name, waits):

    target = normalize_name(name)

    target = QUEUE_ALIASES.get(
        target,
        target
    )

    for api_name, data in waits.items():

        api_normalized = normalize_name(api_name)

        api_normalized = QUEUE_ALIASES.get(
            api_normalized,
            api_normalized
        )

        if target == api_normalized:
            return data

    return None


# ==========================================
# CHARACTER AVAILABILITY
# ==========================================

CHARACTER_ALIASES = {
    "mulan": ["meetmulan"],
    "olaf": ["meetolaf"],
    "anna": ["meetannaandelsa"],
    "elsa": ["meetannaandelsa"],
    "max": ["meetmax"],
    "tiana": ["meettiana"],
    "ariel": ["meetariel"],
    "mirabel": ["meetmirabel"],
    "sorcerermickey": ["sorcerermickey"]
}


def get_character_availability(name, current_time):

    normalized = normalize_name(name)

    possible_names = {
        normalized
    }

    possible_names.update(
        CHARACTER_ALIASES.get(
            normalized,
            []
        )
    )

    rows = availability[
        availability["name"].apply(
            lambda value: normalize_name(value) in possible_names
        )
    ]

    # No matching record: availability is unknown.
    if rows.empty:
        return "unknown"

    for _, slot in rows.iterrows():

        start = parse_time(slot["start_time"])
        end = parse_time(slot["end_time"])

        if start is None or end is None:
            continue

        if start <= current_time <= end:
            return "available"

    return "unavailable"


# ==========================================
# RECOMMENDATION ENGINE
# ==========================================

def build_recommendations(
    park,
    area,
    completed,
    current_time,
    origin=None,
    include_closed=False,
    preferences=None
):

    from preferences import apply_preferences
    attractions_local, shows_local, characters_local, visa_local = [
        apply_preferences(frame, park, preferences or {})
        for frame in (attractions, shows, characters, visa_experiences)]
    now = get_current_time(current_time)

    waits = get_wait_times(park)

    recommendations = []

    # ======================================
    # ATTRACTIONS AND RIDES
    # ======================================

    park_attractions = attractions_local[
        attractions_local["park"] == park
    ]

    for _, item in park_attractions.iterrows():

        name = item["name"]
        category = str(item["type"]).lower()

        if is_completed(name, completed):
            continue

        # Shows and characters are processed separately.
        if category in ("show", "character", "visa_character"):
            continue

        wait = None
        wait_data = None

        # Check Queue-Times for rides and special experiences.
        if category in ("ride", "special"):

            wait_data = find_wait_data(
                name,
                waits
            )

            # Exclude experiences explicitly marked as closed.
            if (
                wait_data is not None
                and wait_data.get("open") is False
                and not include_closed
            ):
                continue

            # Only rides use queue time in the scoring.
            if category == "ride" and wait_data is not None:
                wait = wait_time_score(
                    wait_data.get("wait_time")
                )

        walk = estimate_walk(park, area, item["area"], name, origin)
        walking = walk["walking_minutes"]

        score = calculate_score(
            item["priority"],
            wait,
            walking,
            category
        )

        reasons = []

        if int(item["priority"]) == 1:
            reasons.append("High priority")

        if walking == 0:
            reasons.append("Same area")

        elif walking is not None:
            reasons.append(
                f"{walking} minutes walking"
            )

        if wait_data and wait_data.get("freshness") == "stale":
            reasons.append("Queue data may be outdated")

        if wait is not None:
            reasons.append(
                f"Queue score: {wait}/100"
            )

        recommendations.append({
            "name": name,
            "category": category,
            "park": park,
            "area": item["area"],
            "priority": int(item["priority"]),
            "walking_minutes": walking,
            "walking_distance_m": walk["distance_m"],
            "walking_quality": walk["quality"],
            "walking_access_verified": walk["access_verified"],
            "data_quality": calculate_data_quality(
                wait,
                walking,
                category
            ),
            "wait_time": (
                wait_data.get("wait_time")
                if category == "ride" and wait_data
                else None
            ),
            "score": score,
                        "availability": (
                "unknown"
                if wait_data is None
                else "open"
                if wait_data.get("open") is True
                else "closed"
                if wait_data.get("open") is False
                else "unknown"
            ),

            "reasons": reasons
        })

    # ======================================
    # SHOWS
    # ======================================

    park_shows = shows_local[
        shows_local["park"] == park
    ]

    for (name, show_area), sessions in park_shows.groupby(
        ["name", "area"]
    ):

        if is_completed(name, completed):
            continue

        walk = estimate_walk(park, area, show_area, name, origin)
        walking = walk["walking_minutes"]

        # Cannot verify arrival without walking data.
        if walking is None:
            continue

        feasible_sessions = []

        for _, session in sessions.iterrows():

            start = parse_time(session["hour"])

            if start is None:
                continue

            buffer_minutes = int(
                session["arrival_buffer"]
            )

            arrival = now + timedelta(
                minutes=walking + buffer_minutes
            )

            if arrival <= start:
                feasible_sessions.append(
                    (start, session)
                )

        if not feasible_sessions:
            continue

        feasible_sessions.sort(
            key=lambda entry: entry[0]
        )

        next_start, next_session = feasible_sessions[0]

        score = calculate_score(
            next_session["priority"],
            None,
            walking,
            "show"
        )

        reasons = [
            f"Next session at {next_start.strftime('%H:%M')}"
        ]

        if walking == 0:
            reasons.append("Same area")

        recommendations.append({
            "name": name,
            "category": "show",
            "data_quality": {
                "level": "high" if walking is not None else "low",
                "walking_available": walking is not None,
                "schedule_available": True
            },
            "park": park,
            "area": show_area,
            "priority": int(next_session["priority"]),
            "walking_minutes": walking,
            "walking_distance_m": walk["distance_m"],
            "walking_quality": walk["quality"],
            "walking_access_verified": walk["access_verified"],
            "wait_time": None,
            "next_show_time": next_start.strftime("%H:%M"),
            "duration": int(next_session["duration"]),
            "arrival_buffer": int(next_session["arrival_buffer"]),
            "score": score,
            "reasons": reasons
        })

    # ======================================
    # CHARACTERS
    # ======================================

    park_characters = characters_local[
        (characters_local["park"] == park)
        &
        (characters_local["type"] == "character")
    ]

    for _, character in park_characters.iterrows():

        name = character["name"]

        if is_completed(name, completed):
            continue

        character_status = get_character_availability(
            name,
            now
        )

        if character_status == "unavailable":
            continue

        walk = estimate_walk(park, area, character["area"], name, origin)
        walking = walk["walking_minutes"]

        score = calculate_score(
            character["priority"],
            None,
            walking,
            "character"
        )

        reasons = []

        if int(character["priority"]) == 1:
            reasons.append("High priority character")

        if walking == 0:
            reasons.append("Same area")

        if character_status == "unknown":
            reasons.append("Availability not verified")

        recommendations.append({
            "name": name,
            "category": "character",
            "data_quality": {
                "level": (
                    "high"
                    if walking is not None
                    and character_status == "available"
                    else "medium"
                    if walking is not None
                    else "low"
                ),
                "walking_available": walking is not None,
                "availability_verified": character_status == "available"
            },
            "park": park,
            "area": character["area"],
            "priority": int(character["priority"]),
            "walking_minutes": walking,
            "walking_distance_m": walk["distance_m"],
            "walking_quality": walk["quality"],
            "walking_access_verified": walk["access_verified"],
            "wait_time": None,
            "availability": character_status,
            "score": score,
            "reasons": reasons
        })

    # ======================================
    # DISNEY VISA PHOTO EXPERIENCES
    # ======================================

    park_visa = visa_local[
        visa_local["park"] == park
    ]

    for _, visa in park_visa.iterrows():

        name = visa["name"]

        # Only photo experiences, not discounts.
        if "photo" not in name.lower():
            continue

        if is_completed(name, completed):
            continue

        if "start_time" in visa.index and "end_time" in visa.index:

            start = parse_time(visa["start_time"])
            end = parse_time(visa["end_time"])

            if start is not None and end is not None:
                if not start <= now <= end:
                    continue

        walk = estimate_walk(park, area, visa["area"], name, origin)
        walking = walk["walking_minutes"]

        score = calculate_score(
            visa["priority"],
            None,
            walking,
            "visa"
        )

        recommendations.append({
            "name": name,
            "category": "visa",
            "data_quality": {
                "level": "high" if walking is not None else "low",
                "walking_available": walking is not None,
                "schedule_available": start is not None and end is not None
            },
            "park": park,
            "area": visa["area"],
            "priority": int(visa["priority"]),
            "walking_minutes": walking,
            "walking_distance_m": walk["distance_m"],
            "walking_quality": walk["quality"],
            "walking_access_verified": walk["access_verified"],
            "wait_time": None,
            "score": score,
            "reasons": [
                "Disney Visa photo experience"
            ]
        })

    recommendations.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return recommendations


# ==========================================
# PUBLIC FUNCTIONS
# ==========================================

def recommend(
    park,
    area,
    completed,
    current_time,
    origin=None
):

    results = build_recommendations(
        park,
        area,
        completed,
        current_time,
        origin=origin
    )

    if not results:
        return {
            "message": "No available recommendations.",
            "recommendation": None
        }

    return results[0]


def recommend_top(
    park,
    area,
    completed,
    current_time,
    limit=4,
    max_walking=None,
    origin=None
):
    results = build_recommendations(
        park,
        area,
        completed,
        current_time,
        origin=origin
    )

    # Filter all recommendations before selecting Top 4.
    if max_walking is not None:
        results = [
            item
            for item in results
            if (
                item.get("walking_minutes") is not None
                and item["walking_minutes"] <= max_walking
            )
        ]

    top = results[:limit]

    return [
        {
            **item,
            "rank": index
        }
        for index, item in enumerate(top, start=1)
    ]

def test_queue_aliases_from_live_audit():
    cases = [
        (
            "Meet Mickey & Friends",
            "Meet Beloved Disney Pals at Mickey & Friends",
        ),
        (
            "Disney & Pixar Short Film Festival",
            "Disney and Pixar Short Film Festival",
        ),
        (
            "Town Square Theater",
            "Meet Mickey at Town Square Theater",
        ),
        (
            "Vacation Fun",
            "Vacation Fun - An Original Animated Short with Mickey & Minnie",
        ),
        (
            "Meet Mickey and Minnie at Red Carpet Dreams",
            "Meet Disney Stars at Red Carpet Dreams",
        ),
        (
            "Oasis Exhibits",
            "The Oasis Exhibits",
        ),
        (
            "Adventurers Outpost",
            "Meet Favorite Disney Pals at Adventurers Outpost",
        ),
    ]

    for catalog_name, api_name in cases:
        waits = {
            api_name: {
                "wait_time": 25,
                "open": True,
            }
        }

        result = find_wait_data(catalog_name, waits)

        assert result == waits[api_name], (
            f"Alias failed: {catalog_name} -> {api_name}"
        )