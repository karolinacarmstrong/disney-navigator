from datetime import datetime, timedelta, timezone
import math

from notification_history import (
    save_notification,
    get_last_notification
)


class NotificationEngine:

    def __init__(self, cooldown_minutes=30, minimum_drop=10):
        self.cooldown = timedelta(minutes=cooldown_minutes)
        self.minimum_drop = minimum_drop

        self.last_notifications = {}
        self.previous_waits = {}

    # ==========================================
    # TIME HELPERS
    # ==========================================

    def to_utc(self, value):

        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)

        return value.astimezone(timezone.utc)

    # ==========================================
    # PERSISTENT COOLDOWN
    # ==========================================

    def is_in_cooldown(
        self,
        user_id,
        park,
        name,
        current_time
    ):

        current_time = self.to_utc(current_time)

        key = (user_id, park, name)

        last_memory = self.last_notifications.get(key)

        if last_memory is not None:

            last_memory = self.to_utc(last_memory)

            elapsed = current_time - last_memory

            if timedelta(0) <= elapsed < self.cooldown:
                return True

        previous = get_last_notification(
            user_id,
            park,
            name
        )

        if previous is None:
            return False

        try:
            last_time = datetime.fromisoformat(
                previous["notified_at"]
            )

            last_time = self.to_utc(last_time)

        except (ValueError, TypeError):
            return False

        elapsed = current_time - last_time

        return timedelta(0) <= elapsed < self.cooldown

    # ==========================================
    # PRIORITY FILTERS
    # ==========================================

    def qualifies_for_notification(self, opportunity):

        try:
            priority = int(opportunity["priority"])
            wait = float(opportunity["current_wait"])
            walking = float(opportunity["walking_minutes"])

        except (KeyError, ValueError, TypeError):
            return False

        if not math.isfinite(wait) or not math.isfinite(walking):
            return False

        if wait < 0 or walking < 0:
            return False

        limits = {
            1: {"max_wait": 30, "max_walking": 15},
            2: {"max_wait": 25, "max_walking": 10},
            3: {"max_wait": 10, "max_walking": 5}
        }

        rule = limits.get(priority)

        if rule is None:
            return False

        return (
            wait <= rule["max_wait"]
            and walking <= rule["max_walking"]
        )

    # ==========================================
    # SHORT QUEUE NOTIFICATIONS
    # ==========================================

    def evaluate(
        self,
        opportunities,
        user_id="default",
        current_time=None
    ):

        if current_time is None:
            current_time = datetime.now(timezone.utc)

        current_time = self.to_utc(current_time)

        notifications = []

        for opportunity in opportunities:

            if not self.qualifies_for_notification(opportunity):
                continue

            name = opportunity["name"]
            park = opportunity["park"]
            wait = float(opportunity["current_wait"])

            key = (user_id, park, name)

            previous_wait = self.previous_waits.get(key)

            first_detection = previous_wait is None

            significant_drop = (
                previous_wait is not None
                and previous_wait - wait >= self.minimum_drop
            )

            should_notify = first_detection or significant_drop

            # Update observed wait even when no alert is sent.
            self.previous_waits[key] = wait

            if not should_notify:
                continue

            if self.is_in_cooldown(
                user_id,
                park,
                name,
                current_time
            ):
                continue

            wait_display = int(wait)

            notification = {
                "type": "ride_opportunity",
                "park": park,
                "name": name,
                "current_wait": wait_display,
                "walking_minutes": opportunity["walking_minutes"],
                "priority": opportunity["priority"],
                "title": f"Opportunity: {name}",
                "message": (
                    f"{name} has a {wait_display}-minute wait. "
                    f"Estimated walking time: "
                    f"{opportunity['walking_minutes']} minutes."
                ),
                "created_at": current_time.isoformat()
            }

            save_notification(
                user_id=user_id,
                park=park,
                attraction=name,
                notification_type="ride_opportunity",
                wait_time=wait_display,
                notified_at=current_time
            )

            self.last_notifications[key] = current_time

            notifications.append(notification)

        return notifications

    # ==========================================
    # QUEUE DROP NOTIFICATIONS
    # ==========================================

    def evaluate_queue_drops(
        self,
        opportunities,
        user_id="default",
        current_time=None
    ):
        """
        Evaluate significant, recent queue reductions.
        """

        if current_time is None:
            current_time = datetime.now(timezone.utc)

        current_time = self.to_utc(current_time)

        notifications = []

        minimum_drops = {
            1: 15,
            2: 20,
            3: 30
        }

        for opportunity in opportunities:

            if not opportunity.get("new_observation"):
                continue

            try:
                previous_wait = float(opportunity["previous_wait"])
                current_wait = float(opportunity["current_wait"])
                wait_drop = float(opportunity["wait_drop"])
                priority = int(opportunity["priority"])
                walking = float(opportunity["walking_minutes"])

            except (KeyError, ValueError, TypeError):
                continue

            values = (
                previous_wait,
                current_wait,
                wait_drop,
                walking
            )

            if not all(math.isfinite(value) for value in values):
                continue

            if (
                previous_wait < 0
                or current_wait < 0
                or walking < 0
            ):
                continue

            minimum_drop = minimum_drops.get(priority)

            if minimum_drop is None:
                continue

            if wait_drop < minimum_drop:
                continue

            if walking > 15:
                continue

            source_updated_at = opportunity.get("last_updated")

            if not source_updated_at:
                continue

            try:
                source_time = datetime.fromisoformat(
                    str(source_updated_at).replace("Z", "+00:00")
                )

                source_time = self.to_utc(source_time)

                age_minutes = (
                    current_time - source_time
                ).total_seconds() / 60

            except (ValueError, TypeError, AttributeError):
                continue

            if not 0 <= age_minutes <= 15:
                continue

            name = opportunity["name"]
            park = opportunity["park"]

            key = (user_id, park, name)

            if self.is_in_cooldown(
                user_id,
                park,
                name,
                current_time
            ):
                continue

            notification = {
                "type": "queue_drop",
                "park": park,
                "name": name,
                "priority": priority,
                "previous_wait": int(previous_wait),
                "current_wait": int(current_wait),
                "wait_drop": int(wait_drop),
                "walking_minutes": walking,
                "title": f"Queue drop: {name}",
                "message": (
                    f"{name} dropped from "
                    f"{int(previous_wait)} to "
                    f"{int(current_wait)} minutes. "
                    f"Estimated walk: {walking} minutes."
                ),
                "created_at": current_time.isoformat()
            }

            save_notification(
                user_id=user_id,
                park=park,
                attraction=name,
                notification_type="queue_drop",
                wait_time=int(current_wait),
                notified_at=current_time
            )

            self.last_notifications[key] = current_time

            notifications.append(notification)

        return notifications


notification_engine = NotificationEngine()