from data_loader import (
    attractions,
    shows,
    characters,
    visa_experiences,
    availability
)

from scoring import (
    priority_score,
    area_bonus,
    show_bonus,
    walking_bonus,
    character_bonus,
    visa_bonus,
    availability_bonus
)
from scoring import type_bonus

from area_graph import get_walking_time


def recommend(
        park,
        area,
        completed,
        current_time
):

    best_item = None
    best_score = -9999
    best_reasons = []
    best_type = "attraction"

    # =====================
    # ATTRACTIONS + SHOWS
    # =====================

    remaining = attractions[
        attractions["park"] == park
    ]

    remaining = remaining[
        ~remaining["name"].isin(
            completed
        )
    ]

    for _, item in remaining.iterrows():

        score = 0
        reasons = []

        score += type_bonus(
           item["type"]
        )

        score += priority_score(
            item["priority"]
        )

        score += priority_score(
            item["priority"]
        )

        if item["priority"] == 1:
            reasons.append(
                "Priority 1"
            )

        area_score = area_bonus(
            area,
            item["area"]
        )

        score += area_score

        if area_score > 0:
            reasons.append(
                "Same Area"
            )

        walking = get_walking_time(
            park,
            area,
            item["area"]
        )

        score += walking_bonus(
            walking
        )

        if walking == 0:
            reasons.append(
                "No walking required"
            )

        show_rows = shows[
            shows["name"] ==
            item["name"]
        ]

        for _, show in show_rows.iterrows():

            show_score = show_bonus(
                current_time,
                str(show["hour"])
            )

            score += show_score

            if show_score >= 80:
                reasons.append(
                    "Show starts within 30 minutes"
                )

        if score > best_score:

            best_score = score
            best_item = item
            best_reasons = reasons
            best_type = item["type"]

    # =====================
    # CHARACTERS
    # =====================

    park_characters = characters[
        characters["park"] == park
    ]

    park_characters = park_characters[
        ~park_characters["name"].isin(
            completed
        )
    ]

    for _, character in park_characters.iterrows():

        score = 0
        reasons = []

        score += type_bonus(
            "character"
        )

        score += character_bonus(
            character["priority"]
        )

        if character["priority"] == 1:

            reasons.append(
                "Priority 1 character"
            )

        area_score = area_bonus(
            area,
            character["area"]
        )

        score += area_score

        if area_score > 0:

            reasons.append(
                "Character nearby"
            )

        walking = get_walking_time(
            park,
            area,
            character["area"]
        )

        score += walking_bonus(
            walking
        )

        if walking == 0:

            reasons.append(
                "No walking required"
            )

        availability_rows = availability[
            availability["name"] ==
            character["name"]
        ]

        for _, slot in availability_rows.iterrows():

            availability_score = availability_bonus(
                current_time,
                str(slot["end_time"])
            )

            score += availability_score

            if availability_score >= 100:

                reasons.append(
                    "Closing soon"
                )

        if score > best_score:

            best_score = score
            best_item = character
            best_reasons = reasons
            best_type = "character"

    # =====================
    # VISA
    # =====================

    visa_rows = visa_experiences[
        visa_experiences["park"] == park
    ]

    for _, visa in visa_rows.iterrows():

        score = 0
        reasons = []

        area_score = area_bonus(
            area,
            visa["area"]
        )

        score += area_score

        score += visa_bonus()

        reasons.append(
            "Disney Visa experience"
        )

        if score > best_score:

            best_score = score
            best_item = visa
            best_reasons = reasons
            best_type = "visa"

    walking = get_walking_time(
        park,
        area,
        best_item["area"]
    )

    return {

        "name":
        best_item["name"],

        "category":
        best_type,

        "park":
        best_item["park"],

        "area":
        best_item["area"],

        "walking_minutes":
        walking,

        "score":
        int(best_score),

        "reasons":
        best_reasons
    }