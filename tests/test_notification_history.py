import pytest
import notification_history


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    monkeypatch.setattr(
        notification_history,
        "DB_PATH",
        tmp_path / "notification_history_test.db"
    )


def create_notification(user_id="karolina"):
    notification_history.save_notification(
        user_id=user_id,
        park="HS",
        attraction="Slinky Dog Dash",
        notification_type="queue_drop",
        wait_time=25
    )


def test_list_notifications():
    create_notification()

    notifications = notification_history.get_notifications(
        "karolina"
    )

    assert len(notifications) == 1
    assert notifications[0]["name"] == "Slinky Dog Dash"
    assert notifications[0]["is_read"] is False


def test_mark_notification_read():
    create_notification()

    notification = notification_history.get_notifications(
        "karolina"
    )[0]

    success = notification_history.mark_notification_read(
        "karolina",
        notification["id"]
    )

    assert success is True

    updated = notification_history.get_notifications(
        "karolina"
    )[0]

    assert updated["is_read"] is True
    assert updated["read_at"] is not None


def test_unread_filter():
    create_notification()

    notification = notification_history.get_notifications(
        "karolina"
    )[0]

    notification_history.mark_notification_read(
        "karolina",
        notification["id"]
    )

    unread = notification_history.get_notifications(
        "karolina",
        unread_only=True
    )

    assert unread == []


def test_users_cannot_mark_other_notifications():
    create_notification("karolina")

    notification = notification_history.get_notifications(
        "karolina"
    )[0]

    success = notification_history.mark_notification_read(
        "roger",
        notification["id"]
    )

    assert success is False


def test_mark_read_is_idempotent():
    create_notification()

    notification = notification_history.get_notifications(
        "karolina"
    )[0]

    assert notification_history.mark_notification_read(
        "karolina",
        notification["id"]
    ) is True

    assert notification_history.mark_notification_read(
        "karolina",
        notification["id"]
    ) is True