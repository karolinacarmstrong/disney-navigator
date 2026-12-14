from datetime import datetime, timedelta, timezone

import pytest

import visit_monitor
import visit_state
import notification_history
from notification_engine import NotificationEngine


TEST_TIME = datetime.now(timezone.utc)


@pytest.fixture(autouse=True)
def isolated_databases(tmp_path, monkeypatch):
    monkeypatch.setattr(
        visit_state,
        "DB_PATH",
        tmp_path / "visits.db"
    )

    monkeypatch.setattr(
        notification_history,
        "DB_PATH",
        tmp_path / "notifications.db"
    )


def create_test_visit(
    user_id="karolina",
    active=True,
    notifications_enabled=True
):
    return visit_state.save_visit(
        user_id=user_id,
        park="HS",
        area="Galaxys Edge",
        latitude=28.3543046354271,
        longitude=-81.56133541656854,
        completed=[],
        notifications_enabled=notifications_enabled,
        active=active
    )


def make_wait_data():
    return {
        "Slinky Dog Dash": {
            "wait_time": 25,
            "open": True,
            "previous_wait": 55,
            "wait_drop": 30,
            "new_observation": True,
            "last_updated": TEST_TIME.isoformat()
        }
    }


def test_active_visit_is_selected():
    create_test_visit()

    visits = visit_monitor.get_active_visits()

    assert len(visits) == 1
    assert visits[0]["user_id"] == "karolina"


def test_inactive_visit_is_ignored():
    create_test_visit(active=False)

    visits = visit_monitor.get_active_visits()

    assert visits == []


def test_old_gps_is_rejected():
    visit = create_test_visit()

    visit["location_updated_at"] = (
        TEST_TIME - timedelta(minutes=30)
    ).isoformat()

    assert visit_monitor.location_is_recent(
        visit,
        TEST_TIME
    ) is False


def test_completed_attraction_is_excluded():
    create_test_visit()
    visit = visit_state.mark_completed("karolina", "Slinky Dog Dash")

    opportunities = visit_monitor.build_visit_opportunities(
        visit,
        make_wait_data()
    )

    assert not any(
        item["name"] == "Slinky Dog Dash"
        for item in opportunities
    )


def test_users_are_evaluated_independently(monkeypatch):
    create_test_visit("karolina")
    create_test_visit("roger")

    calls = []

    def fake_evaluate(opportunities, user_id, current_time):
        calls.append(user_id)
        return []

    monkeypatch.setattr(
        visit_monitor.notification_engine,
        "evaluate_queue_drops",
        fake_evaluate
    )

    results = visit_monitor.evaluate_visits(
        {"HS": make_wait_data()},
        now=datetime.now(timezone.utc)
    )

    assert set(results) == {"karolina", "roger"}
    assert set(calls) == {"karolina", "roger"}


def test_significant_drop_generates_notification(monkeypatch):
    create_test_visit()

    engine = NotificationEngine()

    monkeypatch.setattr(
        visit_monitor,
        "notification_engine",
        engine
    )

    now = datetime.now(timezone.utc)

    waits = make_wait_data()
    waits["Slinky Dog Dash"]["last_updated"] = now.isoformat()

    results = visit_monitor.evaluate_visits(
        {"HS": waits},
        now=now
    )

    notifications = results["karolina"]["notifications"]

    assert len(notifications) == 1
    assert notifications[0]["type"] == "queue_drop"
    assert notifications[0]["wait_drop"] == 30

@pytest.mark.parametrize("mode, expected", [
    ("legacy", False),
    ("other_park", True),
    ("undo", True),
    ("reset", True),
    ("empty_authoritative", True),
])
def test_completed_progress_formats(mode, expected):
    visit = create_test_visit()
    if mode == "legacy":
        visit.pop("completed_activities")
        visit["completed"] = ["Slinky Dog Dash"]
    elif mode == "other_park":
        # Synthetic same-name activity in another park.
        visit["completed_activities"] = [{"name": "Slinky Dog Dash", "park": "MK"}]
        visit["completed"] = ["Slinky Dog Dash"]
    elif mode == "empty_authoritative":
        visit["completed"] = ["Slinky Dog Dash"]
    else:
        visit = visit_state.mark_completed("karolina", "Slinky Dog Dash")
        if mode == "undo":
            visit = visit_state.unmark_completed("karolina", visit["completed_activities"][0]["activity_id"])
        else:
            visit = visit_state.reset_completed("karolina", "HS")
    opportunities = visit_monitor.build_visit_opportunities(visit, make_wait_data())
    assert any(item["name"] == "Slinky Dog Dash" for item in opportunities) == expected
