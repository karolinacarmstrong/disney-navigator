from datetime import datetime

import pytest
import pandas as pd
import recommendation as rec

from recommendation import (
    normalize_name,
    parse_time,
    get_current_time,
    priority_score,
    walking_score,
    calculate_score,
    is_completed,
    find_wait_data,
)


@pytest.mark.parametrize(
    "name, expected",
    [
        ("Mickey Mouse", "mickeymouse"),
        ("Mickey & Minnie's Runaway Railway", "mickeyminniesrunawayrailway"),
        ("Festival of the Lion King", "festivalofthelionking"),
        ("São Paulo", "saopaulo"),
        ("", ""),
        (None, ""),
    ],
)
def test_normalize_name(name, expected):
    assert normalize_name(name) == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        ("09:30", datetime(1900, 1, 1, 9, 30)),
        ("14:05", datetime(1900, 1, 1, 14, 5)),
        ("00:00", datetime(1900, 1, 1, 0, 0)),
        ("23:59", datetime(1900, 1, 1, 23, 59)),
        ("invalid", None),
        ("25:00", None),
        (None, None),
    ],
)
def test_parse_time(value, expected):
    assert parse_time(value) == expected


def test_get_current_time_valid():
    assert get_current_time("14:30") == datetime(1900, 1, 1, 14, 30)


@pytest.mark.parametrize("value", ["invalid", "25:00", None, ""])
def test_get_current_time_invalid(value):
    with pytest.raises(ValueError):
        get_current_time(value)


@pytest.mark.parametrize(
    "priority, expected",
    [
        (1, 100),
        (2, 60),
        (3, 20),
        (0, 0),
        (4, 0),
        ("1", 100),
        ("invalid", 0),
        (None, 0),
    ],
)
def test_priority_score(priority, expected):
    assert priority_score(priority) == expected


@pytest.mark.parametrize(
    "minutes, expected",
    [
        (0, 100),
        (2, 90),
        (5, 75),
        (10, 60),
        (15, 40),
        (20, 20),
        (21, 0),
        (None, None),
    ],
)
def test_walking_score(minutes, expected):
    assert walking_score(minutes) == expected


def test_calculate_score_all_components():
    result = calculate_score(
        priority=1,
        wait=100,
        walking=0,
        item_type="ride",
    )

    assert result == 100


def test_calculate_score_without_wait():
    result = calculate_score(
        priority=1,
        wait=None,
        walking=0,
        item_type="ride",
    )

    assert result == 75


def test_calculate_score_without_walking():
    result = calculate_score(
        priority=1,
        wait=100,
        walking=None,
        item_type="ride",
    )

    assert result == 60


def test_is_completed_ignores_case_and_punctuation():
    assert is_completed(
        "Mickey & Minnie's Runaway Railway",
        ["mickey minnies runaway railway"],
    )


def test_is_completed_ignores_accents():
    assert is_completed("São Paulo", ["Sao Paulo"])


def test_is_completed_returns_false_for_unfinished_item():
    assert not is_completed("Space Mountain", ["Pirates of the Caribbean"])


def test_find_wait_data_matches_normalized_names():
    waits = {
        "Space Mountain": {
            "wait_time": 35,
            "open": True,
        }
    }

    result = find_wait_data("Space Mountain", waits)

    assert result == waits["Space Mountain"]


def test_find_wait_data_uses_queue_aliases():
    waits = {
        "Tower of Terror": {
            "wait_time": 45,
            "open": True,
        }
    }

    result = find_wait_data(
        "The Twilight Zone Tower of Terror",
        waits,
    )

    assert result == waits["Tower of Terror"]


def test_find_wait_data_returns_none_when_not_found():
    assert find_wait_data("Unknown Ride", {}) is None





@pytest.mark.parametrize("category", ["show", "character", "visa", "special"])
def test_non_ride_queue_not_applicable(category):
    assert calculate_score(1, None, 0, category) == 100
    assert calculate_score(1, 100, 0, category) == 100
    assert calculate_score(1, None, None, category) == 47


def test_ride_both_expected_components_missing():
    assert calculate_score(1, None, None, "ride") == 35


def test_missing_data_does_not_increase_ride_score():
    assert calculate_score(1, None, 0, "ride") <= calculate_score(1, 0, 0, "ride")
    assert calculate_score(1, 100, None, "ride") <= calculate_score(1, 100, 30, "ride")

def test_queue_alias_jingle_cruise():
    waits = {
        "Jingle Cruise": {
            "wait_time": 35,
            "open": True
        }
    }

    assert find_wait_data(
        "Jungle Cruise", waits
    ) == waits["Jingle Cruise"]


def test_queue_alias_living_with_the_land():
    waits = {
        "Living with the Land – Glimmering Greenhouses": {
            "wait_time": 30,
            "open": True
        }
    }

    assert find_wait_data(
        "Living with the Land", waits
    ) is not None


def test_queue_alias_soarin():
    waits = {
        "Soarin' Across America": {
            "wait_time": 35,
            "open": True
        }
    }

    assert find_wait_data(
        "Soarin' Around the World", waits
    ) is not None


def test_queue_alias_tower_of_terror_trademark():
    waits = {
        "The Twilight Zone™ Tower of Terror": {
            "wait_time": 90,
            "open": True
        }
    }

    assert find_wait_data(
        "The Twilight Zone Tower of Terror", waits
    ) is not None


def test_queue_single_rider_does_not_replace_regular():
    waits = {
        "Test Track Presented by Chevrolet Single Rider": {
            "wait_time": 0,
            "open": True
        },
        "Test Track": {
            "wait_time": 60,
            "open": True
        }
    }

    result = find_wait_data("Test Track", waits)

    assert result["wait_time"] == 60


def test_queue_single_rider_only_is_not_regular():
    waits = {
        "Test Track Presented by Chevrolet Single Rider": {
            "wait_time": 0,
            "open": True
        }
    }

    assert find_wait_data("Test Track", waits) is None


def test_queue_aliases_from_live_audit():
    cases = [
        ("Meet Mickey & Friends",
         "Meet Beloved Disney Pals at Mickey & Friends"),
        ("Disney & Pixar Short Film Festival",
         "Disney and Pixar Short Film Festival"),
        ("Town Square Theater",
         "Meet Mickey at Town Square Theater"),
        ("Vacation Fun",
         "Vacation Fun - An Original Animated Short with Mickey & Minnie"),
        ("Meet Mickey and Minnie at Red Carpet Dreams",
         "Meet Disney Stars at Red Carpet Dreams"),
        ("Oasis Exhibits",
         "The Oasis Exhibits"),
        ("Adventurers Outpost",
         "Meet Favorite Disney Pals at Adventurers Outpost"),
    ]

    for catalog_name, api_name in cases:
        waits = {
            api_name: {
                "wait_time": 25,
                "open": True,
            }
        }

        assert find_wait_data(catalog_name, waits) == waits[api_name]
