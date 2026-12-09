import requests


PARK_IDS = {
    "EPCOT": 5,
    "MK": 6,
    "HS": 7,
    "AK": 8
}


def get_live_waits(park):

    park_id = PARK_IDS.get(park)

    if not park_id:
        return {}

    url = f"https://queue-times.com/parks/{park_id}/queue_times.json"

    response = requests.get(
        url,
        timeout=10
    )

    data = response.json()

    waits = {}

    for land in data.get(
            "lands",
            []
    ):

        for ride in land.get(
                "rides",
                []
        ):

            waits[
                ride["name"]
            ] = {

                "wait_time":
                ride["wait_time"],

                "open":
                ride["is_open"],

                "area":
                land["name"]
            }

    return waits
