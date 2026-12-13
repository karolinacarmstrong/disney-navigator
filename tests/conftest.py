from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"

sys.path.insert(0, str(BACKEND_DIR))


import pytest


@pytest.fixture(autouse=True)
def isolate_queue_cache():
    import queue_service
    queue_service._cache.clear()
    queue_service._last_attempt.clear()
    yield
    queue_service._cache.clear()
    queue_service._last_attempt.clear()
