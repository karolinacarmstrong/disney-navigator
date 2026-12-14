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
        ("MK", "Adventureland", "Frontierland", 5),
        ("MK", "Frontierland", "Tomorrowland", 5),
        ("MK", "Adventureland", "Fantasyland", 3),
        ("MK", "Fantasyland", "Tomorrowland", 2),
    ])

    result = area_graph.get_walking_time("MK", "Adventureland", "Tomorrowland")

    assert result == 5


def test_returns_none_when_no_route_exists(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "Adventureland", "Frontierland", 5),
        ("MK", "Fantasyland", "Tomorrowland", 3),
    ])

    result = area_graph.get_walking_time("MK", "Adventureland", "Tomorrowland")

    assert result is None


def test_connections_are_directional(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "Adventureland", "Frontierland", 5),
    ])

    forward = area_graph.get_walking_time("MK", "Adventureland", "Frontierland")
    backward = area_graph.get_walking_time("MK", "Frontierland", "Adventureland")

    assert forward == 5
    assert backward is None


def test_ignores_negative_and_invalid_weights(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "Adventureland", "Frontierland", -5),
        ("MK", "Adventureland", "Frontierland", "invalid"),
        ("MK", "Adventureland", "Fantasyland", 4),
        ("MK", "Fantasyland", "Frontierland", 3),
    ])

    result = area_graph.get_walking_time("MK", "Adventureland", "Frontierland")

    assert result == 7


def test_does_not_mix_park_connections(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "Adventureland", "Frontierland", 5),
        ("AK", "Africa", "Asia", 2),
    ])

    result = area_graph.get_walking_time("MK", "Adventureland", "Frontierland")

    assert result == 5


def test_rounds_fractional_walking_time_up(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "Adventureland", "Frontierland", 2.8),
    ])

    result = area_graph.get_walking_time("MK", "Adventureland", "Frontierland")

    assert result == 3


def test_ignores_connections_from_other_parks(monkeypatch):
    set_connections(monkeypatch, [
        ("AK", "Africa", "Asia", 2),
    ])

    result = area_graph.get_walking_time("MK", "Adventureland", "Frontierland")

    assert result is None

def test_skips_outdated_queue_entries(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "Adventureland", "Frontierland", 10),
        ("MK", "Adventureland", "Fantasyland", 1),
        ("MK", "Fantasyland", "Frontierland", 1),
        ("MK", "Frontierland", "Tomorrowland", 1),
    ])

    result = area_graph.get_walking_time("MK", "Adventureland", "Z")

    assert result is None


def test_unknown_same_area():
    assert area_graph.get_walking_time("MK", "unknown", "unknown") is None


def test_event_center_excluded(monkeypatch):
    set_connections(monkeypatch, [("EPCOT", "Canada", "Event Center", 2)])
    assert area_graph.canonical_area("EPCOT", "Event Center") == "EPCOT_EVENT_CENTER"
    assert area_graph.build_graph("EPCOT") == {}
    assert area_graph.get_walking_time("EPCOT", "Event Center", "Event Center") is None


def test_invalid_edges(monkeypatch):
    set_connections(monkeypatch, [
        ("MK", "Adventureland", "unknown", 2),
        ("MK", "Adventureland", "Frontierland", 0),
        ("MK", "Adventureland", "Frontierland", float("inf")),
        ("MK", "Adventureland", "Adventureland", 2),
    ])
    assert area_graph.build_graph("MK") == {}


@pytest.mark.parametrize("park", ["AK", "EPCOT", "HS", "MK"])
def test_real_graph_connectivity(park):
    graph = area_graph.build_graph(park)
    assert set(graph) == area_graph.get_routable_areas(park)
    for start in graph:
        visited = {start}
        pending = [start]
        while pending:
            for end in graph[pending.pop()]:
                if end not in visited:
                    visited.add(end)
                    pending.append(end)
        assert visited == set(graph)
        assert all(start in graph[end] for end in graph[start])


def test_production_graph_cached(monkeypatch):
    from unittest.mock import Mock
    area_graph._cached_graph.cache_clear()
    builder = Mock(wraps=area_graph.build_graph)
    monkeypatch.setattr(area_graph, "build_graph", builder)
    try:
        for _ in range(3):
            assert area_graph.get_walking_time("MK", "Adventureland", "Frontierland") == 2
        assert builder.call_count == 1
    finally:
        area_graph._cached_graph.cache_clear()


def test_registry_index_cached(monkeypatch):
    import area_registry
    from unittest.mock import Mock
    area_registry._registry_index.cache_clear()
    loader = Mock(wraps=area_registry.load_registry)
    monkeypatch.setattr(area_registry, "load_registry", loader)
    try:
        for _ in range(3):
            assert area_registry.normalize_area("MK", " fantasyLAND ") == "MK_FANTASYLAND"
            assert "MK_FANTASYLAND" in area_registry.get_routable_areas("MK")
        assert loader.call_count == 1
        areas = area_registry.get_routable_areas("MK")
        areas.clear()
        assert "MK_FANTASYLAND" in area_registry.get_routable_areas("MK")
    finally:
        area_registry._registry_index.cache_clear()
