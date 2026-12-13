import requests
import pytest
from datetime import datetime, timezone, timedelta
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
    stamp = datetime.now(timezone.utc).isoformat()
    data = {
        "lands": [
            {
                "name": "World Discovery",
                "rides": [
                    {
                        "name": "Test Attraction",
                        "wait_time": 25,
                        "is_open": True,
                        "last_updated": stamp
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
        "last_updated": stamp,
        "freshness": "fresh"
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
    assert result["Outside Attraction"]["wait_time"] is None
    assert result["Outside Attraction"]["open"] is None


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


@pytest.mark.parametrize("minutes, expected", [(-3, "unknown"), (-1, "fresh"), (0, "fresh"), (10, "fresh"), (11, "stale"), (20, "stale"), (21, "expired")])
def test_classify_freshness(minutes, expected):
    now = datetime(2026, 12, 13, 18, tzinfo=timezone.utc)
    stamp = (now - timedelta(minutes=minutes)).isoformat()
    assert qs.classify_freshness(stamp, now) == expected


@pytest.mark.parametrize("stamp", [None, "invalid", "2026-12-13T18:00:00"])
def test_invalid_timestamp(stamp):
    assert qs.classify_freshness(stamp) == "unknown"


@pytest.mark.parametrize("minutes, expected", [(15, "stale"), (30, "expired")])
def test_old_data_does_not_record_history(monkeypatch, minutes, expected):
    stamp = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()
    data = {"rides": [{"name": "Ride", "wait_time": 5, "is_open": False, "last_updated": stamp}]}
    monkeypatch.setattr(qs.requests, "get", lambda *a, **kw: FakeResponse(data))
    def forbidden(*a, **kw):
        pytest.fail("Old data must not enter history")
    monkeypatch.setattr(qs, "save_wait", forbidden)
    monkeypatch.setattr(qs, "get_previous_wait", forbidden)
    ride = qs.get_wait_times("MK", record_history=True)["Ride"]
    assert ride["freshness"] == expected
    assert ride["new_observation"] is False
    assert ride["wait_drop"] is None
    assert ride["open"] is (False if minutes == 15 else None)
    assert ride["wait_time"] == (5 if minutes == 15 else None)


@pytest.mark.parametrize("value", [-1, None, "15", True, 2.5, {}, float("nan")])
def test_invalid_wait_is_unknown(monkeypatch, value):
    stamp = datetime.now(timezone.utc).isoformat()
    data = {"rides": [{"name": "Ride", "wait_time": value, "is_open": True, "last_updated": stamp}]}
    monkeypatch.setattr(qs.requests, "get", lambda *a, **kw: FakeResponse(data))
    monkeypatch.setattr(qs, "save_wait", lambda **kw: pytest.fail("Invalid wait entered history"))
    result = qs.get_wait_times("MK", record_history=True)["Ride"]
    assert result["wait_time"] is None
    assert result["open"] is True
    assert result["new_observation"] is False


@pytest.mark.parametrize("value", [None, "false", 0, 1])
def test_invalid_open_is_unknown(monkeypatch, value):
    stamp = datetime.now(timezone.utc).isoformat()
    data = {"rides": [{"name": "Ride", "wait_time": 0, "is_open": value, "last_updated": stamp}]}
    monkeypatch.setattr(qs.requests, "get", lambda *a, **kw: FakeResponse(data))
    result = qs.get_wait_times("MK")["Ride"]
    assert result["open"] is None
    assert result["wait_time"] == 0


@pytest.mark.parametrize("data", [None, [], "invalid", 42])
def test_invalid_root(monkeypatch, data):
    monkeypatch.setattr(qs.requests, "get", lambda *a, **kw: FakeResponse(data))
    assert qs.get_wait_times("MK") == {}


def test_malformed_records_preserve_valid_rides(monkeypatch):
    stamp = datetime.now(timezone.utc).isoformat()
    good = {"name": "Ride", "wait_time": 0, "is_open": True, "last_updated": stamp}
    data = {"lands": [None, {"rides": None}, {"rides": [None, {}, {"name": 4}, {"name": " "}, good]}], "rides": {"bad": True}}
    monkeypatch.setattr(qs.requests, "get", lambda *a, **kw: FakeResponse(data))
    result = qs.get_wait_times("MK")
    assert list(result) == ["Ride"]
    assert result["Ride"]["wait_time"] == 0
    assert result["Ride"]["open"] is True
