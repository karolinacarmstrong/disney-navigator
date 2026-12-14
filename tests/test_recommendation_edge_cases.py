from datetime import datetime

import pandas as pd
import pytest
import recommendation as rec

@pytest.fixture(autouse=True)
def restore_availability(monkeypatch):
    monkeypatch.setattr(
        rec,
        "availability",
        rec.availability.copy()
    )

def test_get_walking_minutes_same_area(monkeypatch):
    def unexpected_call(*args):
        raise AssertionError("Walking graph should not be called")

    monkeypatch.setattr(rec, "get_walking_time", unexpected_call)

    assert rec.get_walking_minutes(
        "MK", "Tomorrowland", "Tomorrowland"
    ) == 0


@pytest.mark.parametrize("walking_result", [None, 999, 1200])
def test_get_walking_minutes_without_valid_route(
    monkeypatch, walking_result
):
    monkeypatch.setattr(
        rec, "get_walking_time",
        lambda *args, **kwargs: walking_result
    )

    assert rec.get_walking_minutes(
        "MK", "Tomorrowland", "Fantasyland"
    ) is None


def test_get_walking_minutes_returns_valid_route(monkeypatch):
    monkeypatch.setattr(
        rec, "get_walking_time",
        lambda *args, **kwargs: 7
    )

    assert rec.get_walking_minutes(
        "MK", "Tomorrowland", "Fantasyland"
    ) == 7


def test_character_availability_uses_alias():
    rec.availability = pd.DataFrame([
        {
            "name": "Meet Mulan",
            "start_time": "09:00",
            "end_time": "17:00",
            "priority": 1,
        }
    ])

    result = rec.get_character_availability(
        "Mulan",
        datetime.strptime("12:00", "%H:%M")
    )

    assert result == "available"


def test_character_availability_returns_unavailable():
    rec.availability = pd.DataFrame([
        {
            "name": "Meet Mulan",
            "start_time": "09:00",
            "end_time": "17:00",
            "priority": 1,
        }
    ])

    result = rec.get_character_availability(
        "Mulan",
        datetime.strptime("18:00", "%H:%M")
    )

    assert result == "unavailable"


def test_character_availability_returns_unknown():
    rec.availability = pd.DataFrame(columns=[
        "name", "start_time", "end_time", "priority"
    ])

    result = rec.get_character_availability(
        "Unknown Character",
        datetime.strptime("12:00", "%H:%M")
    )

    assert result == "unknown"


def test_recommend_returns_first_result(monkeypatch):
    expected = {
        "name": "Space Mountain",
        "category": "ride",
    }

    monkeypatch.setattr(
        rec, "build_recommendations",
        lambda *args, **kwargs: [expected]
    )

    result = rec.recommend(
        "MK", "Tomorrowland", [], "09:00"
    )

    assert result == expected


def test_recommend_returns_message_when_empty(monkeypatch):
    monkeypatch.setattr(
        rec, "build_recommendations",
        lambda *args, **kwargs: []
    )

    result = rec.recommend(
        "MK", "Tomorrowland", [], "09:00"
    )

    assert result == {
        "message": "No available recommendations.",
        "recommendation": None,
    }


def test_recommend_top_assigns_ranks(monkeypatch):
    recommendations = [
        {"name": "Space Mountain"},
        {"name": "Peter Pan"},
        {"name": "Haunted Mansion"},
    ]

    monkeypatch.setattr(
        rec, "build_recommendations",
        lambda *args, **kwargs: recommendations
    )

    result = rec.recommend_top(
        "MK", "Tomorrowland", [], "09:00", limit=2
    )

    assert len(result) == 2
    assert result[0]["rank"] == 1
    assert result[1]["rank"] == 2
    assert result[0]["name"] == "Space Mountain"
    assert result[1]["name"] == "Peter Pan"


def test_character_availability_skips_invalid_time_slots(monkeypatch):
    monkeypatch.setattr(
        rec, "availability",
        pd.DataFrame([
            {
                "name": "Meet Mulan",
                "start_time": "invalid",
                "end_time": "invalid",
                "priority": 1,
            },
            {
                "name": "Meet Mulan",
                "start_time": "09:00",
                "end_time": "17:00",
                "priority": 1,
            },
        ])
    )

    result = rec.get_character_availability(
        "Mulan",
        datetime.strptime("12:00", "%H:%M")
    )

    assert result == "available"
