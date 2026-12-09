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
    availability_bonus,
    type_bonus
)

from area_graph import get_walking_time


def recommend_top(
        park,
        area,
        completed,
        current_time
):

    recommendations = []

    # ==================
    # ATTRACTIONS
    # ==================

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

        score += priority_score(
            item["priority"]
        )

        score += type_bonus(
            item["type"]
        )

        area_score = area_bonus(
            area,
            item["area"]
        )

        score += area_score

        walking = get_walking_time(
            park,
            area,
            item["area"]
        )

        score += walking_bonus(
            walking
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

        recommendations.append(
            {
                "name":
                item["name"],

                "category":
                item["type"],

                "park":
                item["park"],

                "area":
                item["area"],

                "walking_minutes":
                walking,

                "score":
                int(score),

                "reasons":
                reasons
            }
        )

    # ==================
    # CHARACTERS
    # ==================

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

        score += character_bonus(
            character["priority"]
        )

        area_score = area_bonus(
            area,
            character["area"]
        )

        score += area_score

        walking = get_walking_time(
            park,
            area,
            character["area"]
        )

        score += walking_bonus(
            walking
        )

        availability_rows = availability[
            availability["name"] ==
            character["name"]
        ]

        for _, slot in availability_rows.iterrows():

            avail_score = availability_bonus(
                current_time,
                str(slot["end_time"])
            )

            score += avail_score

            if avail_score >= 100:

                reasons.append(
                    "Closing soon"
                )

        recommendations.append(
            {
                "name":
                character["name"],

                "category":
                "character",

                "park":
                character["park"],

                "area":
                character["area"],

                "walking_minutes":
                walking,

                "score":
                int(score),

                "reasons":
                reasons
            }
        )

    # ==================
    # VISA
    # ==================

    visa_rows = visa_experiences[
        visa_experiences["park"] == park
    ]

    for _, visa in visa_rows.iterrows():

        score = visa_bonus()

        recommendations.append(
            {
                "name":
                visa["name"],

                "category":
                "visa",

                "park":
                visa["park"],

                "area":
                visa["area"],

                "walking_minutes":
                get_walking_time(
                    park,
                    area,
                    visa["area"]
                ),

                "score":
                score,

                "reasons":
                [
                    "Disney Visa experience"
                ]
            }
        )

    recommendations = sorted(
        recommendations,
        key=lambda x: x["score"],
        reverse=True
    )

    top = recommendations[:4]

    for rank, rec in enumerate(
        top,
        start=1
    ):

        rec["rank"] = rank

    return top