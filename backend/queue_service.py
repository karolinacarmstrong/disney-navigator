
import requests

PARK_IDS = {
    "EPCOT": 5,
    "MK": 6,
    "HS": 7,
    "AK": 8
}


def get_wait_times(park):

    park_id = PARK_IDS.get(park.upper())

    if not park_id:
        return {}

    url = f"https://queue-times.com/parks/{park_id}/queue_times.json"

    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()

        data = response.json()

        waits = {}

        for land in data.get("lands", []):

            for ride in land.get("rides", []):

                waits[ride["name"]] = {
                    "wait_time": ride.get("wait_time"),
                    "open": ride.get("is_open"),
                    "area": land.get("name"),
                    "last_updated": ride.get("last_updated")
                }

        # Algumas atrações aparecem fora de uma land
        for ride in data.get("rides", []):

            waits[ride["name"]] = {
                "wait_time": ride.get("wait_time"),
                "open": ride.get("is_open"),
                "area": "Other",
                "last_updated": ride.get("last_updated")
            }

        return waits

    except requests.RequestException as e:
        print(f"Queue-Times API error: {e}")
        return {}

    except (ValueError, KeyError) as e:
        print(f"Data processing error: {e}")
        return {}
