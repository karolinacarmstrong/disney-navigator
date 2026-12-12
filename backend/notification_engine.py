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
            if not self.qualifies_for_notification(opportunity):
                continue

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

    def qualifies_for_notification(self, opportunity):
        
        priority = int(opportunity["priority"])
        wait = float(opportunity["current_wait"])
        walking = float(opportunity["walking_minutes"])

        limits = {
            1: {
                "max_wait": 30,
                "max_walking": 15
            },
            2: {
                "max_wait": 25,
                "max_walking": 10
            },
            3: {
                "max_wait": 10,
                "max_walking": 5
            }
        }

        rule = limits.get(priority)

        if rule is None:
            return False

        return (
            wait <= rule["max_wait"]
            and walking <= rule["max_walking"]
        )


notification_engine = NotificationEngine()