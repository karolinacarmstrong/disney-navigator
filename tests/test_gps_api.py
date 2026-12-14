import json
import pytest
from fastapi.testclient import TestClient
import main


@pytest.fixture
def client():
    return TestClient(
        main.app,
        raise_server_exceptions=False
    )


LOCATION = {
    "park": "MK",
    "area": "Main Street USA",
    "distance_meters": 120.0,
}


# ---------------------------------------------------------
# GET /location/gps
# ---------------------------------------------------------

def test_location_gps_success(client, monkeypatch):
    calls = []

    def fake_identify_area(**kwargs):
        calls.append(kwargs)
        return LOCATION

    monkeypatch.setattr(
        main,
        "identify_area",
        fake_identify_area
    )

    response = client.get(
        "/location/gps",
        params={
            "park": "MK",
            "latitude": 28.417,
            "longitude": -81.581,
        }
    )

    assert response.status_code == 200
    assert response.json() == {
        "status": "success",
        "location": LOCATION,
    }

    assert calls == [{
        "park": "MK",
        "latitude": 28.417,
        "longitude": -81.581,
    }]


def test_location_gps_value_error_returns_400(
    client,
    monkeypatch
):
    def fake_identify_area(**kwargs):
        raise ValueError("Invalid latitude.")

    monkeypatch.setattr(
        main,
        "identify_area",
        fake_identify_area
    )

    response = client.get(
        "/location/gps",
        params={
            "park": "MK",
            "latitude": 28.417,
            "longitude": -81.581,
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid latitude."


def test_location_gps_not_found_returns_404(
    client,
    monkeypatch
):
    monkeypatch.setattr(
        main,
        "identify_area",
        lambda **kwargs: None
    )

    response = client.get(
        "/location/gps",
        params={
            "park": "MK",
            "latitude": 28.417,
            "longitude": -81.581,
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "No registered park area found near this location."
    )


@pytest.mark.parametrize(
    "latitude, longitude",
    [
        (91, -81.581),
        (-91, -81.581),
        (28.417, 181),
        (28.417, -181),
    ]
)
def test_location_gps_out_of_range_returns_400(
    client,
    latitude,
    longitude
):
    response = client.get(
        "/location/gps",
        params={
            "park": "MK",
            "latitude": latitude,
            "longitude": longitude,
        }
    )

    assert response.status_code == 400


@pytest.mark.parametrize(
    "params",
    [
        {"park": "MK", "latitude": "invalid", "longitude": -81.581},
        {"park": "MK", "latitude": 28.417},
        {"latitude": 28.417, "longitude": -81.581},
    ]
)
def test_location_gps_invalid_request_returns_422(
    client,
    params
):
    response = client.get(
        "/location/gps",
        params=params
    )

    assert response.status_code == 422


# ---------------------------------------------------------
# POST /recommend/gps
# POST /recommendations/gps
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "endpoint, service_name, response_key, expected_result",
    [
        (
            "/recommend/gps",
            "recommend",
            "recommendation",
            {"name": "Pirates of the Caribbean"},
        ),
        (
            "/recommendations/gps",
            "recommend_top",
            "recommendations",
            [{"name": "Pirates of the Caribbean"}],
        ),
    ]
)
def test_gps_recommendation_success(
    client,
    monkeypatch,
    endpoint,
    service_name,
    response_key,
    expected_result
):
    location_calls = []
    recommendation_calls = []

    def fake_identify_area(**kwargs):
        location_calls.append(kwargs)
        return LOCATION

    def fake_recommend(*args, **kwargs):
        recommendation_calls.append((args, kwargs))
        return expected_result

    monkeypatch.setattr(
        main,
        "identify_area",
        fake_identify_area
    )

    monkeypatch.setattr(
        main,
        service_name,
        fake_recommend
    )

    response = client.post(
        endpoint,
        json={
            "park": "MK",
            "latitude": 28.417,
            "longitude": -81.581,
            "completed": ["Haunted Mansion"],
            "current_time": "14:30",
        }
    )

    assert response.status_code == 200

    body = response.json()

    assert body["location"] == LOCATION
    assert body[response_key] == expected_result

    assert location_calls == [{
        "park": "MK",
        "latitude": 28.417,
        "longitude": -81.581,
    }]

    assert recommendation_calls == [
        (
            ("MK", "Main Street USA", ["Haunted Mansion"], "14:30"),
            {"origin": (28.417, -81.581)}
        )
    ]


@pytest.mark.parametrize(
    "endpoint",
    [
        "/recommend/gps",
        "/recommendations/gps",
    ]
)
def test_gps_recommendation_location_value_error_returns_400(
    client,
    monkeypatch,
    endpoint
):
    def fake_identify_area(**kwargs):
        raise ValueError("Invalid coordinates.")

    monkeypatch.setattr(
        main,
        "identify_area",
        fake_identify_area
    )

    response = client.post(
        endpoint,
        json={
            "park": "MK",
            "latitude": 28.417,
            "longitude": -81.581,
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid coordinates."


@pytest.mark.parametrize(
    "endpoint",
    [
        "/recommend/gps",
        "/recommendations/gps",
    ]
)
def test_gps_recommendation_location_not_found_returns_404(
    client,
    monkeypatch,
    endpoint
):
    monkeypatch.setattr(
        main,
        "identify_area",
        lambda **kwargs: None
    )

    response = client.post(
        endpoint,
        json={
            "park": "MK",
            "latitude": 28.417,
            "longitude": -81.581,
        }
    )

    assert response.status_code == 404


# ---------------------------------------------------------
# POST validation: HTTP 422
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "payload",
    [
        {
            "park": "MK",
            "longitude": -81.581,
        },
        {
            "park": "MK",
            "latitude": 28.417,
        },
        {
            "latitude": 28.417,
            "longitude": -81.581,
        },
        {
            "park": "MK",
            "latitude": "invalid",
            "longitude": -81.581,
        },
        {
            "park": "MK",
            "latitude": True,
            "longitude": -81.581,
        },
        {
            "park": "MK",
            "latitude": 91,
            "longitude": -81.581,
        },
        {
            "park": "MK",
            "latitude": 28.417,
            "longitude": 181,
        },
        {
            "park": "MK",
            "latitude": float("nan"),
            "longitude": -81.581,
        },
        {
            "park": "MK",
            "latitude": 28.417,
            "longitude": float("inf"),
        },
    ]
)
@pytest.mark.parametrize(
    "endpoint",
    [
        "/recommend/gps",
        "/recommendations/gps",
    ]
)
def test_gps_recommendation_invalid_payload_returns_422(
    client,
    endpoint,
    payload
):
    response = client.post(
    endpoint,
    content=json.dumps(payload, allow_nan=True),
    headers={"Content-Type": "application/json"}
)

    assert response.status_code == 422

    body = response.json()

    assert "detail" in body
    assert isinstance(body["detail"], list)


# ---------------------------------------------------------
# Unexpected recommendation service errors
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "endpoint, service_name",
    [
        ("/recommend/gps", "recommend"),
        ("/recommendations/gps", "recommend_top"),
    ]
)
def test_recommendation_service_error_returns_500(
    client,
    monkeypatch,
    endpoint,
    service_name
):
    monkeypatch.setattr(
        main,
        "identify_area",
        lambda **kwargs: LOCATION
    )

    def fake_recommend(*args, **kwargs):
        raise RuntimeError("Unexpected recommendation error.")

    monkeypatch.setattr(
        main,
        service_name,
        fake_recommend
    )

    response = client.post(
        endpoint,
        json={
            "park": "MK",
            "latitude": 28.417,
            "longitude": -81.581,
        }
    )

    assert response.status_code == 500
