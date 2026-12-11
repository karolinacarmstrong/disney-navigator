from recommendation import recommend_top

SCENARIOS = [
    {
        "name": "AK - Africa",
        "park": "AK",
        "area": "Africa",
        "time": "11:40",
        "completed": [
            "Avatar Flight of Passage",
            "Na'vi River Journey"
        ]
    },
    {
        "name": "EPCOT - France",
        "park": "EPCOT",
        "area": "France",
        "time": "15:00",
        "completed": [
            "Remy's Ratatouille Adventure"
        ]
    },
    {
        "name": "HS - Galaxy's Edge",
        "park": "HS",
        "area": "Galaxys Edge",
        "time": "14:00",
        "completed": [
            "Star Wars: Rise of the Resistance",
            "Millennium Falcon: Smugglers Run"
        ]
    },
    {
        "name": "MK - Adventureland",
        "park": "MK",
        "area": "Adventureland",
        "time": "10:00",
        "completed": [
            "Jungle Cruise",
            "Pirates of the Caribbean"
        ]
    }
]

for scenario in SCENARIOS:

    print(f"\n===== {scenario['name']} =====")

    recommendations = recommend_top(
        park=scenario["park"],
        area=scenario["area"],
        completed=scenario["completed"],
        current_time=scenario["time"],
        limit=4
    )

    for item in recommendations:

        print(
            f"\n#{item['rank']} {item['name']}"
        )

        print(
            "Score:",
            item["score"]
        )

        print(
            "Category:",
            item["category"]
        )

        print(
            "Walking:",
            item.get("walking_minutes")
        )

        print(
            "Wait:",
            item.get("wait_time")
        )

        print(
            "Data quality:",
            item.get("data_quality")
        )

        print(
            "Reasons:",
            item.get("reasons")
        )