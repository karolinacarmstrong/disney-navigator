import pandas as pd
import pytest

import area_graph


def set_connections(monkeypatch, rows):
    df = pd.DataFrame(
        rows,
        columns=[
            "park",
            "from_area",
            "to_area",
            "walking_minutes",
        ],
    )

    monkeypatch.setattr(area_graph, "area_connections", df)


def test_same_area_returns_zero(monkeypatch):
    set_connections(monkeypatch, [])

    result = area_graph.get_walking_time(
        "MK", "Fantasyland", "Fantasyland"
    )

    assert result == 0


def test_direct_connection(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "Adventureland", "Frontierland", 5),
    ])

    result = area_graph.get_walking_time(
        "MK", "Adventureland", "Frontierland"
    )

    assert result == 5


def test_finds_shortest_path(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "A", "B", 5),
        ("MK", "B", "D", 5),
        ("MK", "A", "C", 3),
        ("MK", "C", "D", 2),
    ])

    result = area_graph.get_walking_time("MK", "A", "D")

    assert result == 5


def test_returns_none_when_no_route_exists(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "A", "B", 5),
        ("MK", "C", "D", 3),
    ])

    result = area_graph.get_walking_time("MK", "A", "D")

    assert result is None


def test_connections_are_directional(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "A", "B", 5),
    ])

    forward = area_graph.get_walking_time("MK", "A", "B")
    backward = area_graph.get_walking_time("MK", "B", "A")

    assert forward == 5
    assert backward is None


def test_ignores_negative_and_invalid_weights(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "A", "B", -5),
        ("MK", "A", "B", "invalid"),
        ("MK", "A", "C", 4),
        ("MK", "C", "B", 3),
    ])

    result = area_graph.get_walking_time("MK", "A", "B")

    assert result == 7


def test_does_not_mix_park_connections(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "A", "B", 5),
        ("AK", "A", "B", 2),
    ])

    result = area_graph.get_walking_time("MK", "A", "B")

    assert result == 5


def test_rounds_fractional_walking_time_up(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "A", "B", 2.8),
    ])

    result = area_graph.get_walking_time("MK", "A", "B")

    assert result == 3


def test_ignores_connections_from_other_parks(monkeypatch):
    set_connections(monkeypatch, [
        ("AK", "A", "B", 2),
    ])

    result = area_graph.get_walking_time("MK", "A", "B")

    assert result is None

def test_skips_outdated_queue_entries(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "A", "B", 10),
        ("MK", "A", "C", 1),
        ("MK", "C", "B", 1),
        ("MK", "B", "D", 1),
    ])

    result = area_graph.get_walking_time("MK", "A", "Z")

    assert result is None
