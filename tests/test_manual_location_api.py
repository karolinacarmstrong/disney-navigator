
import pytest
from fastapi.testclient import TestClient

import main
import visit_state as vs


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(vs, "DB_FOLDER", tmp_path)
    monkeypatch.setattr(
        vs, "DB_PATH", tmp_path / "manual_location.db"
    )

    vs.save_visit(
        user_id="test_user",
        park="MK",
        area="Tomorrowland",
        latitude=28.418,
        longitude=-81.581,
        completed=["Space Mountain"],
        notifications_enabled=False,
        active=True
    )

    return TestClient(main.app)


def test_manual_location_preserves_progress(client):
    before = vs.get_visit("test_user")

    response = client.post(
        "/visits/test_user/location/manual",
        json={"park": "MK", "area": "Fantasyland"}
    )

    assert response.status_code == 200

    result = response.json()

    assert result["park"] == "MK"
    assert result["area"] == "MK_FANTASYLAND"
    assert result["latitude"] is None
    assert result["longitude"] is None
    assert result["location_updated_at"] is None

    for field in (
        "completed",
        "notifications_enabled",
        "active"
    ):
        assert result[field] == before[field]

    assert vs.get_visit("test_user") == result


def test_manual_location_changes_park(client):
    response = client.post(
        "/visits/test_user/location/manual",
        json={"park": "EPCOT", "area": "Canada"}
    )

    assert response.status_code == 200
    assert response.json()["park"] == "EPCOT"
    assert response.json()["area"] == "EPCOT_CANADA"


def test_manual_location_accepts_canonical_area(client):
    response = client.post(
        "/visits/test_user/location/manual",
        json={
            "park": "MK",
            "area": "MK_FANTASYLAND"
        }
    )

    assert response.status_code == 200
    assert response.json()["area"] == "MK_FANTASYLAND"


def test_manual_location_unknown_user(client):
    response = client.post(
        "/visits/missing_user/location/manual",
        json={"park": "MK", "area": "Fantasyland"}
    )

    assert response.status_code == 404


@pytest.mark.parametrize("payload", [
    {"park": "INVALID", "area": "Fantasyland"},
    {"park": "MK", "area": "Invalid Area"},
    {"park": "MK", "area": "EPCOT_CANADA"},
    {"park": "EPCOT", "area": "EPCOT_EVENT_CENTER"},
    {"park": "MK", "area": ""},
    {"park": "", "area": "Fantasyland"},
    {"park": "MK"},
    {"area": "Fantasyland"},
    {},
])
def test_invalid_manual_location_preserves_visit(
    client, payload
):
    before = vs.get_visit("test_user")

    response = client.post(
        "/visits/test_user/location/manual",
        json=payload
    )

    assert response.status_code == 422
    assert vs.get_visit("test_user") == before


def test_gps_update_preserves_progress(
    client, monkeypatch
):
    before = vs.get_visit("test_user")

    monkeypatch.setattr(
        main,
        "get_gps_location",
        lambda request: {
            "park": "MK",
            "area": "Fantasyland",
            "area_id": "MK_FANTASYLAND"
        }
    )

    response = client.post(
        "/visits/test_user/location",
        json={
            "park": "MK",
            "latitude": 28.420,
            "longitude": -81.581
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["area"] == "MK_FANTASYLAND"
    assert result["latitude"] == 28.420
    assert result["longitude"] == -81.581
    assert result["location_updated_at"] is not None

    for field in (
        "completed",
        "notifications_enabled",
        "active"
    ):
        assert result[field] == before[field]

    assert vs.get_visit("test_user") == result
