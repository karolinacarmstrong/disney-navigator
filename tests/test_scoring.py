import pytest
from scoring import wait_time_score


@pytest.mark.parametrize(
    "wait_time, expected",
    [
        (None, None),
        ("invalid", None),
        ([], None),
        (-1, None),
        (-0.5, None),
        (0, 100),
        (15, 100),
        (15.1, 90),
        (25, 90),
        (25.1, 75),
        (35, 75),
        (35.1, 60),
        (45, 60),
        (45.1, 40),
        (55, 40),
        (55.1, 20),
        (70, 20),
        (70.1, 0),
        ("20", 90),
    ],
)
def test_wait_time_score(wait_time, expected):
    assert wait_time_score(wait_time) == expected
