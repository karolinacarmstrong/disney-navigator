import threading
import time
import logging

from datetime import datetime, timezone
from visit_monitor import evaluate_visits
from queue_service import get_wait_times


logger = logging.getLogger(__name__)


class QueueMonitor:

    def __init__(
        self,
        parks=None,
        interval_seconds=300
    ):
        self.parks = parks or [
            "AK",
            "EPCOT",
            "HS",
            "MK"
        ]

        if interval_seconds < 60:
            raise ValueError(
                "Monitoring interval must be at least 60 seconds."
            )

        self.interval_seconds = interval_seconds

        self._stop_event = threading.Event()
        self._thread = None
        self._lock = threading.Lock()

        self.last_check = {}
        self.last_results = {}

    def check_once(self):
        """
        Consult Queue-Times once for each park.
        New source updates are stored by queue_service.
        """

        results = {}
        park_waits = {}
        waits = get_wait_times(
            park,
            record_history=True
        )
        park_waits[park] = waits

        for park in self.parks:

            try:
                waits = get_wait_times(
                    park,
                    record_history=True
                )

                new_updates = sum(
                    1
                    for ride in waits.values()
                    if ride.get("new_observation")
                )

                results[park] = {
                    "checked_at": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "attractions_received": len(waits),
                    "new_updates": new_updates
                }

                self.last_check[park] = results[park]["checked_at"]

            except Exception:
                logger.exception(
                    "Queue monitoring failed for %s",
                    park
                )

                results[park] = {
                    "error": "Monitoring failed"
                }


        visit_results = evaluate_visits(
            park_waits
        )

        results["visits"] = visit_results
        
        with self._lock:
            self.last_results = results

        return results

    def _run(self):

        while not self._stop_event.is_set():

            self.check_once()

            if self._stop_event.wait(
                self.interval_seconds
            ):
                break

    def start(self):

        with self._lock:

            if (
                self._thread is not None
                and self._thread.is_alive()
            ):
                return False

            self._stop_event.clear()

            self._thread = threading.Thread(
                target=self._run,
                daemon=True,
                name="DisneyQueueMonitor"
            )

            self._thread.start()

        return True

    def stop(self):

        self._stop_event.set()

        thread = self._thread

        if thread is not None:
            thread.join(timeout=5)

    def status(self):

        with self._lock:

            running = (
                self._thread is not None
                and self._thread.is_alive()
            )

            return {
                "running": running,
                "parks": self.parks,
                "interval_seconds": self.interval_seconds,
                "last_results": self.last_results
            }


queue_monitor = QueueMonitor()