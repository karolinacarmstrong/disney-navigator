import recommendation as rec
import recommendations as wrapper


def test_recommend_top_forwards_arguments_and_returns_result(monkeypatch):
    expected = [{"name": "Test attraction"}]
    captured = {}

    def fake_recommend_top_engine(*args):
        captured["args"] = args
        return expected

    monkeypatch.setattr(
        wrapper,
        "recommend_top_engine",
        fake_recommend_top_engine
    )

    result = wrapper.recommend_top(
        "MK",
        "Fantasyland",
        ["Space Mountain"],
        "10:30"
    )

    assert captured["args"] == (
        "MK",
        "Fantasyland",
        ["Space Mountain"],
        "10:30"
    )
    assert result is expected


def test_calculate_score_returns_zero_when_total_weight_is_zero(monkeypatch):
    monkeypatch.setattr(
        rec,
        "WEIGHTS",
        {
            "priority": 0,
            "wait": 0,
            "walking": 0,
            "type": 0,
        }
    )

    result = rec.calculate_score(
        priority=1,
        wait=100,
        walking=0,
        item_type="ride"
    )

    assert result == 0
