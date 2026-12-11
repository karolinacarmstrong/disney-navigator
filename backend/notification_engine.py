from datetime import datetime, timedelta


class NotificationEngine:

    def __init__(
        self,
        cooldown_minutes=30,
        minimum_drop=10
    ):
        self.cooldown = timedelta(
            minutes=cooldown_minutes
        )

        self.minimum_drop = minimum_drop

        self.last_notifications = {}
        self.previous_waits = {}

    def evaluate(
        self,
        opportunities,
        user_id="default",
        current_time=None
    ):

        if current_time is None:
            current_time = datetime.now()

        notifications = []

        for opportunity in opportunities:

            name = opportunity["name"]
            park = opportunity["park"]
            wait = opportunity["current_wait"]

            key = (user_id, park, name)

            previous_wait = self.previous_waits.get(key)

            last_notification = self.last_notifications.get(key)

            # First opportunity detected
            first_detection = previous_wait is None

            # Significant queue reduction
            significant_drop = (
                previous_wait is not None
                and previous_wait - wait >= self.minimum_drop
            )

            should_notify = (
                first_detection
                or significant_drop
            )

            # Respect notification cooldown
            if last_notification is not None:

                elapsed = current_time - last_notification

                if elapsed < self.cooldown:
                    should_notify = False

            self.previous_waits[key] = wait

            if not should_notify:
                continue

            notification = {
                "type": "ride_opportunity",
                "park": park,
                "name": name,
                "current_wait": wait,
                "walking_minutes": opportunity["walking_minutes"],
                "priority": opportunity["priority"],
                "title": f"Opportunity: {name}",
                "message": (
                    f"{name} has a {wait}-minute wait. "
                    f"Estimated walking time: "
                    f"{opportunity['walking_minutes']} minutes."
                ),
                "created_at": current_time.isoformat()
            }

            notifications.append(notification)

            self.last_notifications[key] = current_time

        return notifications


notification_engine = NotificationEngine()