from datetime import datetime, timedelta, timezone
import pytest
import notification_history
from notification_engine import NotificationEngine

@pytest.fixture(autouse=True)
def isolated_notification_database(tmp_path, monkeypatch):

    test_db = tmp_path / "notification_history_test.db"

    monkeypatch.setattr(
        notification_history,
        "DB_PATH",
        test_db
    )
    
TEST_TIME = datetime(
    2026, 12, 12, 19, 0,
    tzinfo=timezone.utc
)


def make_opportunity(
    previous_wait=55,
    current_wait=25,
    new_observation=True,
    priority=2,
    walking=2,
    source_time=TEST_TIME
):
    return {
        "name": "Slinky Dog Dash",
        "park": "HS",
        "priority": priority,
        "walking_minutes": walking,
        "previous_wait": previous_wait,
        "current_wait": current_wait,
        "wait_drop": previous_wait - current_wait,
        "new_observation": new_observation,
        "last_updated": source_time.isoformat()
    }


def test_significant_queue_drop_generates_notification():

    engine = NotificationEngine()

    opportunity = make_opportunity(
        previous_wait=55,
        current_wait=25
    )

    result = engine.evaluate_queue_drops(
        opportunities=[opportunity],
        user_id="karolina",
        current_time=TEST_TIME
    )

    assert len(result) == 1

    assert result[0]["type"] == "queue_drop"

    assert result[0]["wait_drop"] == 30


def test_small_queue_drop_does_not_notify():

    engine = NotificationEngine()

    opportunity = make_opportunity(
        previous_wait=55,
        current_wait=50
    )

    result = engine.evaluate_queue_drops(
        opportunities=[opportunity],
        user_id="karolina",
        current_time=TEST_TIME
    )

    assert result == []


def test_duplicate_source_update_does_not_notify():

    engine = NotificationEngine()

    opportunity = make_opportunity(
        new_observation=False
    )

    result = engine.evaluate_queue_drops(
        opportunities=[opportunity],
        user_id="karolina",
        current_time=TEST_TIME
    )

    assert result == []


def test_notification_cooldown():

    engine = NotificationEngine(
        cooldown_minutes=30
    )

    first = make_opportunity(
        previous_wait=55,
        current_wait=25
    )

    first_result = engine.evaluate_queue_drops(
        opportunities=[first],
        user_id="karolina",
        current_time=TEST_TIME
    )

    assert len(first_result) == 1

    second_time = TEST_TIME + timedelta(
        minutes=5
    )

    second = make_opportunity(
        previous_wait=25,
        current_wait=5,
        source_time=second_time
    )

    second_result = engine.evaluate_queue_drops(
        opportunities=[second],
        user_id="karolina",
        current_time=second_time
    )

    assert second_result == []