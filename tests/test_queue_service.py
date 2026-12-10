import requests
import queue_service as qs


class FakeResponse:
    def __init__(self, data=None, error=None):
        self.data = data
        self.error = error

    def raise_for_status(self):
        if self.error:
            raise self.error

    def json(self):
        if isinstance(self.data, Exception):
            raise self.data
        return self.data


def test_get_wait_times_uses_correct_park_url(monkeypatch):
    calls = []

    def fake_get(url, timeout):
        calls.append((url, timeout))
        return FakeResponse({"lands": [], "rides": []})

    monkeypatch.setattr(qs.requests, "get", fake_get)

    result = qs.get_wait_times("EPCOT")

    assert result == {}
    assert calls == [
        ("https://queue-times.com/parks/5/queue_times.json", 15)
    ]


def test_get_wait_times_invalid_park_does_not_call_api(monkeypatch):
    def unexpected_call(*args, **kwargs):
        raise AssertionError("API should not be called")

    monkeypatch.setattr(qs.requests, "get", unexpected_call)

    assert qs.get_wait_times("INVALID") == {}


def test_get_wait_times_extracts_rides_inside_lands(monkeypatch):
    data = {
        "lands": [
            {
                "name": "World Discovery",
                "rides": [
                    {
                        "name": "Test Attraction",
                        "wait_time": 25,
                        "is_open": True,
                        "last_updated": "2026-12-09T10:00:00"
                    }
                ]
            }
        ],
        "rides": []
    }

    monkeypatch.setattr(
        qs.requests,
        "get",
        lambda *args, **kwargs: FakeResponse(data)
    )

    result = qs.get_wait_times("EPCOT")

    assert result["Test Attraction"] == {
        "wait_time": 25,
        "open": True,
        "area": "World Discovery",
        "last_updated": "2026-12-09T10:00:00"
    }


def test_get_wait_times_extracts_rides_outside_lands(monkeypatch):
    data = {
        "lands": [],
        "rides": [
            {
                "name": "Outside Attraction",
                "wait_time": 10,
                "is_open": True,
                "last_updated": None
            }
        ]
    }

    monkeypatch.setattr(
        qs.requests,
        "get",
        lambda *args, **kwargs: FakeResponse(data)
    )

    result = qs.get_wait_times("MK")

    assert result["Outside Attraction"]["area"] == "Other"
    assert result["Outside Attraction"]["wait_time"] == 10


def test_get_wait_times_handles_http_error(monkeypatch):
    response = FakeResponse(
        error=requests.HTTPError("HTTP error")
    )

    monkeypatch.setattr(
        qs.requests,
        "get",
        lambda *args, **kwargs: response
    )

    assert qs.get_wait_times("AK") == {}


def test_get_wait_times_handles_connection_error(monkeypatch):
    def fake_get(*args, **kwargs):
        raise requests.ConnectionError("Connection failed")

    monkeypatch.setattr(qs.requests, "get", fake_get)

    assert qs.get_wait_times("HS") == {}


def test_get_wait_times_handles_invalid_json(monkeypatch):
    response = FakeResponse(data=ValueError("Invalid JSON"))

    monkeypatch.setattr(
        qs.requests,
        "get",
        lambda *args, **kwargs: response
    )

    assert qs.get_wait_times("AK") == {}


def test_get_wait_times_handles_missing_ride_name(monkeypatch):
    data = {
        "lands": [
            {
                "name": "World Discovery",
                "rides": [{"wait_time": 20}]
            }
        ],
        "rides": []
    }

    monkeypatch.setattr(
        qs.requests,
        "get",
        lambda *args, **kwargs: FakeResponse(data)
    )

    assert qs.get_wait_times("EPCOT") == {}
