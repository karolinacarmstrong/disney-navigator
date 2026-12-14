import pytest
import visit_state


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    monkeypatch.setattr(
        visit_state,
        "DB_PATH",
        tmp_path / "visit_state_test.db"
    )


def test_save_and_get_visit():
    visit = visit_state.save_visit(
        user_id="karolina",
        park="HS",
        area="Galaxys Edge",
        latitude=28.3543046354271,
        longitude=-81.56133541656854,
        completed=["Star Wars: Rise of the Resistance"]
    )

    assert visit["area"] == "HS_GALAXYS_EDGE"
    assert visit["active"] is True
    assert visit["location_updated_at"] is not None


def test_mark_completed():
    visit_state.save_visit(
        user_id="roger",
        park="AK",
        area="Africa"
    )

    visit = visit_state.mark_completed(
        "roger",
        "Kilimanjaro Safaris"
    )

    assert "Kilimanjaro Safaris" in visit["completed"]

    # Completing the same attraction twice must not duplicate it.
    visit = visit_state.mark_completed(
        "roger",
        "Kilimanjaro Safaris"
    )

    assert visit["completed"].count("Kilimanjaro Safaris") == 1


def test_users_are_independent():
    visit_state.save_visit("karolina", "MK", "Fantasyland")
    visit_state.save_visit("roger", "MK", "Tomorrowland")

    assert visit_state.get_visit("karolina")["area"] == "MK_FANTASYLAND"
    assert visit_state.get_visit("roger")["area"] == "MK_TOMORROWLAND"


def test_unknown_area_rejected():
    with pytest.raises(ValueError):
        visit_state.save_visit(
            "karolina",
            "HS",
            "Unknown Area"
        )


def test_partial_gps_rejected():
    with pytest.raises(ValueError):
        visit_state.save_visit(
            "karolina",
            "HS",
            "Echo Lake",
            latitude=28.35
        )


def test_progress_preserves_location_timestamp():
    visit_state.save_visit(
        "karolina",
        "HS",
        "Galaxys Edge",
        latitude=28.3543046354271,
        longitude=-81.56133541656854
    )

    before = visit_state.get_visit("karolina")

    visit_state.mark_completed(
        "karolina",
        "Slinky Dog Dash"
    )

    after = visit_state.get_visit("karolina")

    assert (
        before["location_updated_at"]
        == after["location_updated_at"]
    )


def test_location_only_persistence(tmp_path, monkeypatch):
    import visit_state as vs

    monkeypatch.setattr(vs, "DB_FOLDER", tmp_path)
    monkeypatch.setattr(vs, "DB_PATH", tmp_path / "location.db")

    vs.save_visit(
        user_id="location_test",
        park="MK",
        area="Tomorrowland",
        latitude=28.418,
        longitude=-81.581,
        completed=["Space Mountain"],
        notifications_enabled=False,
        active=True
    )

    before = vs.get_visit("location_test")

    after = vs.save_visit_location(
        "location_test", "MK", "Fantasyland"
    )

    assert after["area"] == "MK_FANTASYLAND"
    assert after["latitude"] is None
    assert after["longitude"] is None
    assert after["location_updated_at"] is None

    for field in (
        "completed",
        "notifications_enabled",
        "active"
    ):
        assert after[field] == before[field]

    after = vs.save_visit_location(
        "location_test",
        "MK",
        "Tomorrowland",
        latitude=28.418,
        longitude=-81.581
    )

    assert after["area"] == "MK_TOMORROWLAND"
    assert after["latitude"] == 28.418
    assert after["longitude"] == -81.581
    assert after["location_updated_at"] is not None

    for field in (
        "completed",
        "notifications_enabled",
        "active"
    ):
        assert after[field] == before[field]


def test_location_only_rejects_invalid_updates(
    tmp_path, monkeypatch
):
    import pytest
    import visit_state as vs

    monkeypatch.setattr(vs, "DB_FOLDER", tmp_path)
    monkeypatch.setattr(vs, "DB_PATH", tmp_path / "location.db")

    vs.save_visit("location_test", "MK", "Tomorrowland")

    before = vs.get_visit("location_test")

    invalid_updates = [
        ("location_test", "INVALID", "Tomorrowland"),
        ("location_test", "MK", "Invalid Area"),
        ("location_test", "EPCOT", "EPCOT_EVENT_CENTER"),
        ("missing_user", "MK", "Tomorrowland"),
        ("location_test", "MK", "Tomorrowland", 28.418),
        ("location_test", "MK", "Tomorrowland", 91, -81.581),
    ]

    for args in invalid_updates:
        with pytest.raises(ValueError):
            vs.save_visit_location(*args)

    assert vs.get_visit("location_test") == before


def test_visit_database_connections_are_closed(
    tmp_path, monkeypatch
):
    import pytest
    import visit_state as vs

    db_path = tmp_path / "connection_test.db"

    monkeypatch.setattr(vs, "DB_FOLDER", tmp_path)
    monkeypatch.setattr(vs, "DB_PATH", db_path)

    vs.save_visit("connection_test", "MK", "Tomorrowland")
    vs.get_visit("connection_test")
    vs.mark_completed("connection_test", "Space Mountain")

    vs.save_visit_location(
        "connection_test", "MK", "Fantasyland"
    )

    with pytest.raises(ValueError):
        vs.save_visit_location(
            "missing_user", "MK", "Fantasyland"
        )

    db_path.unlink()

    assert not db_path.exists()


def test_legacy_migration_and_undo():
    from contextlib import closing
    import json
    with closing(visit_state.get_connection()) as conn, conn:
        conn.execute("INSERT INTO visit_state (user_id, park, area, completed, updated_at) VALUES (?, ?, ?, ?, ?)",
                     ('legacy', 'MK', 'MK_MAIN_STREET', json.dumps(['Star Wars: Rise of the Resistance', 'Star Tours - The Adventures Continue', 'unknown']), visit_state.utc_now()))
    before = visit_state.get_visit('legacy')
    assert len(before['completed_activities']) == 2
    assert all(item['park'] == 'HS' and item['completed_at'] is None for item in before['completed_activities'])
    assert before['unresolved_activities'] == ['unknown']
    item = before['completed_activities'][0]
    visit_state.unmark_completed('legacy', item['activity_id'])
    visit_state.save_visit('legacy', 'MK', 'MK_MAIN_STREET', completed=before['completed'])
    after = visit_state.get_visit('legacy')
    assert item['name'] not in after['completed']
    assert len(after['completed_activities']) == 1
    assert after['unresolved_activities'] == ['unknown']


def test_concurrent_completion_and_location_preserved():
    from concurrent.futures import ThreadPoolExecutor
    before = visit_state.save_visit('parallel', 'HS', 'Echo Lake', latitude=28.35, longitude=-81.56)
    names = ['Star Wars: Rise of the Resistance', 'Star Tours - The Adventures Continue']
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda name: visit_state.mark_completed('parallel', name), names))
    after = visit_state.get_visit('parallel')
    assert set(after['completed']) == set(names)
    assert all(item['completed_at'] for item in after['completed_activities'])
    for field in ('park', 'area', 'latitude', 'longitude', 'location_updated_at'):
        assert before[field] == after[field]
    visit_state.save_visit('other', 'HS', 'Echo Lake')
    visit_state.mark_completed('other', names[0])
    item = next(i for i in after['completed_activities'] if i['name'] == names[0])
    visit_state.unmark_completed('parallel', item['activity_id'])
    assert visit_state.get_visit('other')['completed'] == [names[0]]
    assert visit_state.get_visit('parallel')['completed'] == [names[1]]



def test_reset_park_preserves_other_progress_and_location():
    names = ["Star Wars: Rise of the Resistance", "Star Tours - The Adventures Continue",
             "Space Mountain", "unknown"]
    before = visit_state.save_visit("reset", "MK", "Tomorrowland", completed=names,
                                    latitude=28.418, longitude=-81.581)
    visit_state.save_visit("other", "HS", "Echo Lake", completed=names[:2])
    after = visit_state.reset_completed("reset", "HS")
    assert after["completed"] == ["Space Mountain", "unknown"]
    assert after["unresolved_activities"] == ["unknown"]
    assert all(item["park"] == "MK" for item in after["completed_activities"])
    for field in ("park", "area", "latitude", "longitude", "location_updated_at", "active", "notifications_enabled"):
        assert after[field] == before[field]
    assert visit_state.get_visit("other")["completed"] == names[:2]
    assert visit_state.reset_completed("reset", "HS") == after
    assert visit_state.get_visit("reset") == after


def test_reset_park_api_validation():
    from fastapi.testclient import TestClient
    from main import app
    visit_state.save_visit("reset", "MK", "Tomorrowland", completed=["Space Mountain"])
    client = TestClient(app)
    url = "/visits/reset/completed"
    before = visit_state.get_visit("reset")
    assert client.delete(url).status_code == 422
    assert client.delete(url, params={"park": "INVALID"}).status_code == 422
    assert client.delete("/visits/missing/completed", params={"park": "MK"}).status_code == 404
    assert visit_state.get_visit("reset") == before
    response = client.delete(url, params={"park": "MK"})
    assert response.status_code == 200
    assert response.json()["completed_activities"] == []
    assert visit_state.get_visit("reset")["completed"] == []
