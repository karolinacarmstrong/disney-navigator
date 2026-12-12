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