from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
import main
from models import RecommendationRequest


@pytest.mark.parametrize("instant, expected", [
    (datetime(2027, 1, 1, 14, tzinfo=timezone.utc), "09:00"),
    (datetime(2027, 7, 1, 14, tzinfo=timezone.utc), "10:00"),
    (datetime(2027, 1, 1, 2, tzinfo=timezone.utc), "21:00"),
])
def test_default_park_time(monkeypatch, instant, expected):
    class Clock:
        @staticmethod
        def now(tz):
            return instant.astimezone(tz)
    monkeypatch.setattr(main, "datetime", Clock)
    assert main.get_request_time(SimpleNamespace(current_time=None)) == expected


def test_explicit_park_time():
    assert main.get_request_time(SimpleNamespace(current_time="08:30")) == "08:30"


@pytest.mark.parametrize("endpoint, target, kwargs", [
    (main.next_activity, "recommend", {}),
    (main.top_recommendations, "recommend_top", {}),
    (main.top_recommendations, "recommend_top", {"max_walking": 10}),
])
def test_recommendations_default_to_park_time(monkeypatch, endpoint, target, kwargs):
    monkeypatch.setattr(main, "get_request_time", lambda request: "09:15")
    monkeypatch.setattr(main, target, lambda *args, **kw: args[3])
    request = RecommendationRequest(park="MK", area="Fantasyland", completed=[])
    assert endpoint(request, **kwargs) == "09:15"
