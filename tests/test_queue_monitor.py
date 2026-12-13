import queue_monitor


def test_monitor_checks_all_parks(monkeypatch):

    calls = []

    def fake_get_wait_times(park, record_history=False):

        calls.append((park, record_history))

        return {
            "Test Ride": {
                "wait_time": 20,
                "new_observation": True
            }
        }

    monkeypatch.setattr(
        queue_monitor,
        "get_wait_times",
        fake_get_wait_times
    )

    monitor = queue_monitor.QueueMonitor(
        parks=["AK", "HS"],
        interval_seconds=300
    )

    results = monitor.check_once()

    assert calls == [
        ("AK", True),
        ("HS", True)
    ]

    assert results["AK"]["new_updates"] == 1
    assert results["HS"]["new_updates"] == 1


def test_monitor_rejects_short_interval():

    try:
        queue_monitor.QueueMonitor(
            interval_seconds=10
        )

        assert False

    except ValueError:
        assert True


def test_monitor_status():

    monitor = queue_monitor.QueueMonitor(
        parks=["MK"],
        interval_seconds=300
    )

    status = monitor.status()

    assert status["running"] is False
    assert status["parks"] == ["MK"]
    assert status["interval_seconds"] == 300