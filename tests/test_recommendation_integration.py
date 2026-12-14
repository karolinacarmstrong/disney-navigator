import pandas as pd
import recommendation as rec


def walk_result(minutes):
    return {"walking_minutes": minutes, "distance_m": None, "quality": "area_estimate" if minutes is not None else "unknown", "access_verified": False}


def configure_data(monkeypatch, attractions=None, shows=None, walking=0, waits=None):
    monkeypatch.setattr(
        rec, "attractions",
        pd.DataFrame(attractions or [], columns=[
            "park", "area", "name", "type", "priority"
        ])
    )

    monkeypatch.setattr(
        rec, "shows",
        pd.DataFrame(shows or [], columns=[
            "park", "area", "name", "priority",
            "hour", "duration", "arrival_buffer"
        ])
    )

    monkeypatch.setattr(
        rec, "characters",
        pd.DataFrame(columns=[
            "park", "area", "name", "priority", "type"
        ])
    )

    monkeypatch.setattr(
        rec, "visa_experiences",
        pd.DataFrame(columns=[
            "park", "area", "name", "type", "priority",
            "start_time", "end_time", "notes"
        ])
    )

    monkeypatch.setattr(
        rec, "availability",
        pd.DataFrame(columns=[
            "name", "start_time", "end_time", "priority"
        ])
    )

    monkeypatch.setattr(rec, "get_wait_times", lambda park: waits or {})
    monkeypatch.setattr(rec, "estimate_walk", lambda *args: walk_result(walking))
    monkeypatch.setattr(rec, "get_character_availability", lambda *args: "unknown")


def test_excludes_completed_attraction(monkeypatch):
    configure_data(
        monkeypatch,
        attractions=[
            ("MK", "Tomorrowland", "Space Mountain", "ride", 1),
            ("MK", "Fantasyland", "Peter Pan", "ride", 2),
        ],
    )

    result = rec.build_recommendations(
        "MK", "Tomorrowland", ["Space Mountain"], "09:00"
    )

    names = [item["name"] for item in result]

    assert "Space Mountain" not in names
    assert "Peter Pan" in names


def test_excludes_closed_ride(monkeypatch):
    configure_data(
        monkeypatch,
        attractions=[
            ("MK", "Tomorrowland", "Space Mountain", "ride", 1),
        ],
        waits={
            "Space Mountain": {
                "wait_time": 35,
                "open": False,
            }
        },
    )

    result = rec.build_recommendations(
        "MK", "Tomorrowland", [], "09:00"
    )

    assert result == []


def test_selects_next_feasible_show_session(monkeypatch):
    configure_data(
        monkeypatch,
        shows=[
            ("AK", "Africa", "Festival of the Lion King", 1, "09:00", 30, 15),
            ("AK", "Africa", "Festival of the Lion King", 1, "10:00", 30, 15),
            ("AK", "Africa", "Festival of the Lion King", 1, "11:00", 30, 15),
        ],
        walking=10,
    )

    result = rec.build_recommendations(
        "AK", "Africa", [], "09:00"
    )

    assert len(result) == 1
    assert result[0]["name"] == "Festival of the Lion King"
    assert result[0]["next_show_time"] == "10:00"


def test_excludes_show_without_walking_data(monkeypatch):
    configure_data(
        monkeypatch,
        shows=[
            ("AK", "Africa", "Festival of the Lion King", 1, "10:00", 30, 15),
        ],
        walking=None,
    )

    result = rec.build_recommendations(
        "AK", "Africa", [], "09:00"
    )

    assert result == []


def test_recommends_available_and_unknown_characters(monkeypatch):
    configure_data(monkeypatch, walking=0)

    monkeypatch.setattr(
        rec, "characters",
        pd.DataFrame([
            ("MK", "Tomorrowland", "Mulan", 1, "character"),
            ("MK", "Fantasyland", "Olaf", 2, "character"),
            ("MK", "Main Street", "Duffy", 1, "mascot"),
            ("AK", "Africa", "Mickey", 1, "character"),
        ], columns=["park", "area", "name", "priority", "type"])
    )

    statuses = {
        "Mulan": "available",
        "Olaf": "unknown",
    }
    monkeypatch.setattr(
        rec, "get_character_availability",
        lambda name, now: statuses[name]
    )

    result = rec.build_recommendations(
        "MK", "Tomorrowland", [], "12:00"
    )

    by_name = {item["name"]: item for item in result}

    assert set(by_name) == {"Mulan", "Olaf"}
    assert by_name["Mulan"]["availability"] == "available"
    assert "High priority character" in by_name["Mulan"]["reasons"]
    assert "Same area" in by_name["Mulan"]["reasons"]
    assert by_name["Olaf"]["availability"] == "unknown"
    assert "Availability not verified" in by_name["Olaf"]["reasons"]


def test_excludes_unavailable_and_completed_characters(monkeypatch):
    configure_data(monkeypatch, walking=0)

    monkeypatch.setattr(
        rec, "characters",
        pd.DataFrame([
            ("MK", "Tomorrowland", "Mulan", 1, "character"),
            ("MK", "Fantasyland", "Tiana", 2, "character"),
        ], columns=["park", "area", "name", "priority", "type"])
    )

    monkeypatch.setattr(
        rec, "get_character_availability",
        lambda name, now: "unavailable"
    )

    result = rec.build_recommendations(
        "MK", "Tomorrowland", ["Tiana"], "12:00"
    )

    assert result == []


def test_recommends_visa_photo_experiences_at_time_boundaries(monkeypatch):
    configure_data(monkeypatch, walking=0)

    monkeypatch.setattr(
        rec, "visa_experiences",
        pd.DataFrame([
            ("MK", "Tomorrowland", "Disney PhotoPass Studio",
             "photo", 1, "10:00", "11:00", ""),
            ("MK", "Fantasyland", "Photo Spot",
             "photo", 2, "09:00", "10:00", ""),
            ("MK", "Main Street", "Visa Card Discount",
             "discount", 1, "09:00", "11:00", ""),
        ], columns=[
            "park", "area", "name", "type", "priority",
            "start_time", "end_time", "notes"
        ])
    )

    result = rec.build_recommendations(
        "MK", "Tomorrowland", [], "10:00"
    )

    by_name = {item["name"]: item for item in result}

    assert set(by_name) == {
        "Disney PhotoPass Studio",
        "Photo Spot",
    }

    for item in result:
        assert item["category"] == "visa"
        assert item["reasons"] == [
            "Disney Visa photo experience"
        ]


def test_excludes_out_of_window_and_completed_visa_experiences(
    monkeypatch
):
    configure_data(monkeypatch, walking=0)

    monkeypatch.setattr(
        rec, "visa_experiences",
        pd.DataFrame([
            ("MK", "Tomorrowland", "Early Photo Spot",
             "photo", 1, "08:00", "09:00", ""),
            ("MK", "Fantasyland", "Completed PhotoPass",
             "photo", 1, "09:00", "11:00", ""),
        ], columns=[
            "park", "area", "name", "type", "priority",
            "start_time", "end_time", "notes"
        ])
    )

    result = rec.build_recommendations(
        "MK", "Tomorrowland", ["Completed PhotoPass"], "10:00"
    )

    assert result == []

def test_attraction_filters_scores_and_reasons(monkeypatch):
    configure_data(
        monkeypatch,
        attractions=[
            ("MK", "Tomorrowland", "Space Mountain", "ride", 1),
            ("MK", "Liberty Square", "Haunted Mansion", "ride", 2),
            ("MK", "Adventureland", "Pirates of the Caribbean", "attraction", 1),
            ("MK", "Fantasyland", "Completed Ride", "ride", 1),
            ("MK", "Fantasyland", "Festival Show", "show", 1),
            ("MK", "Fantasyland", "Mulan", "character", 1),
            ("MK", "Fantasyland", "Visa Photo Character", "visa_character", 1),
        ],
        waits={
            "Space Mountain": {
                "wait_time": 15,
                "open": True,
            }
        },
    )

    def walking_time(park, current_area, target_area):
        return {
            "Tomorrowland": 0,
            "Liberty Square": 6,
            "Adventureland": 8,
        }.get(target_area)

    monkeypatch.setattr(
        rec, "estimate_walk", lambda park, area, target, *args: walk_result(walking_time(park, area, target))
    )

    result = rec.build_recommendations(
        "MK",
        "Tomorrowland",
        ["Completed Ride"],
        "09:00",
    )

    by_name = {item["name"]: item for item in result}

    assert set(by_name) == {
        "Space Mountain",
        "Haunted Mansion",
        "Pirates of the Caribbean",
    }

    space = by_name["Space Mountain"]
    assert space["wait_time"] == 15
    assert space["walking_minutes"] == 0
    assert "High priority" in space["reasons"]
    assert "Same area" in space["reasons"]
    assert "Queue score: 100/100" in space["reasons"]

    haunted = by_name["Haunted Mansion"]
    assert haunted["wait_time"] is None
    assert haunted["walking_minutes"] == 6
    assert "6 minutes walking" in haunted["reasons"]

    pirates = by_name["Pirates of the Caribbean"]
    assert pirates["walking_minutes"] == 8
    assert "High priority" in pirates["reasons"]
    assert "8 minutes walking" in pirates["reasons"]

def test_show_filters_invalid_and_completed_sessions(monkeypatch):
    configure_data(
        monkeypatch,
        shows=[
            ("AK", "Africa", "Completed Show", 1, "10:00", 30, 15),
            ("AK", "Africa", "Invalid Time Show", 1, "invalid", 30, 15),
            ("AK", "Africa", "Too Early Show", 1, "09:05", 30, 15),
        ],
        walking=0,
    )

    result = rec.build_recommendations(
        "AK",
        "Africa",
        ["Completed Show"],
        "09:00",
    )

    assert result == []


def test_show_recommendation_includes_same_area_reason(monkeypatch):
    configure_data(
        monkeypatch,
        shows=[
            ("AK", "Africa", "Festival of the Lion King", 1, "10:00", 30, 15),
        ],
        walking=0,
    )

    result = rec.build_recommendations(
        "AK", "Africa", [], "09:00"
    )

    assert len(result) == 1

    show = result[0]

    assert show["name"] == "Festival of the Lion King"
    assert show["next_show_time"] == "10:00"
    assert show["walking_minutes"] == 0
    assert "Same area" in show["reasons"]


def test_real_walking_service_in_recommendations(monkeypatch):
    from walking_service import estimate_walk
    configure_data(monkeypatch, attractions=[("AK", "Africa", "Kilimanjaro Safaris", "ride", 1)])
    monkeypatch.setattr(rec, "estimate_walk", estimate_walk)
    manual = rec.recommend("AK", "Africa", [], "09:00")
    assert manual["walking_minutes"] is None
    assert manual["walking_quality"] == "unknown"
    gps = rec.recommend("AK", "Africa", [], "09:00", origin=(28.3597746, -81.5924074))
    assert gps["walking_quality"] == "osm_candidate"
    assert gps["walking_minutes"] >= 1
    assert gps["walking_access_verified"] is False
    assert gps["walking_distance_m"] >= 0
    fallback = rec.recommend("AK", "Asia", [], "09:00")
    assert fallback["walking_quality"] == "area_estimate"
    assert fallback["walking_minutes"] > 0
