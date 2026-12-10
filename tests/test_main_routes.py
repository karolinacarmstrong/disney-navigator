
import pandas as pd
import main

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    return TestClient(
        main.app,
        raise_server_exceptions=False
    )


def test_health_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"status": "running"}


def test_get_attractions_returns_records(client, monkeypatch):
    data = pd.DataFrame([
        {
            "park": "MK",
            "area": "Fantasyland",
            "name": "Test Attraction"
        }
    ])

    monkeypatch.setattr(main, "attractions", data)

    response = client.get("/attractions")

    assert response.status_code == 200
    assert response.json() == [
        {
            "park": "MK",
            "area": "Fantasyland",
            "name": "Test Attraction"
        }
    ]


def test_recommend_endpoint_forwards_parameters(client, monkeypatch):
    calls = []

    def fake_recommend(*args):
        calls.append(args)
        return {"name": "Test Attraction"}

    monkeypatch.setattr(main, "recommend", fake_recommend)

    payload = {
        "park": "MK",
        "area": "Fantasyland",
        "completed": ["Space Mountain"],
        "current_time": "10:30"
    }

    response = client.post("/recommend", json=payload)

    assert response.status_code == 200
    assert response.json() == {"name": "Test Attraction"}
    assert calls == [
        ("MK", "Fantasyland", ["Space Mountain"], "10:30")
    ]


def test_recommendations_endpoint_forwards_parameters(client, monkeypatch):
    calls = []

    def fake_recommend_top(*args):
        calls.append(args)
        return [{"name": "Test Attraction", "rank": 1}]

    monkeypatch.setattr(main, "recommend_top", fake_recommend_top)

    payload = {
        "park": "MK",
        "area": "Fantasyland",
        "completed": [],
        "current_time": "11:00"
    }

    response = client.post("/recommendations", json=payload)

    assert response.status_code == 200
    assert response.json() == [
        {"name": "Test Attraction", "rank": 1}
    ]
    assert calls == [
        ("MK", "Fantasyland", [], "11:00")
    ]


def test_waits_endpoint_forwards_park(client, monkeypatch):
    calls = []

    def fake_get_wait_times(park):
        calls.append(park)
        return {"Space Mountain": {"wait_time": 25}}

    monkeypatch.setattr(main, "get_wait_times", fake_get_wait_times)

    response = client.get("/waits", params={"park": "MK"})

    assert response.status_code == 200
    assert response.json() == {
        "Space Mountain": {"wait_time": 25}
    }
    assert calls == ["MK"]


def test_waits_by_park_endpoint_forwards_park(client, monkeypatch):
    calls = []

    def fake_get_wait_times(park):
        calls.append(park)
        return {"Test Attraction": {"wait_time": 15}}

    monkeypatch.setattr(main, "get_wait_times", fake_get_wait_times)

    response = client.get("/waits/MK")

    assert response.status_code == 200
    assert response.json() == {
        "Test Attraction": {"wait_time": 15}
    }
    assert calls == ["MK"]

