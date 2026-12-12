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
    
        def evaluate_queue_drops(
            self,
            opportunities,
            user_id="default",
            current_time=None
        ):
            """
            Evaluates significant queue reductions.

            Only new and recent Queue-Times observations
            can generate drop notifications.
            """

        from datetime import datetime, timezone

        if current_time is None:
            current_time = datetime.now(timezone.utc)

        elif current_time.tzinfo is None:
            current_time = current_time.replace(
                tzinfo=timezone.utc
            )

        notifications = []

        minimum_drops = {
            1: 15,
            2: 20,
            3: 30
        }

        for opportunity in opportunities:

            if not opportunity.get("new_observation"):
                continue

            previous_wait = opportunity.get("previous_wait")
            current_wait = opportunity.get("current_wait")
            wait_drop = opportunity.get("wait_drop")

            if (
                previous_wait is None
                or current_wait is None
                or wait_drop is None
            ):
                continue

            priority = int(opportunity["priority"])

            minimum_drop = minimum_drops.get(priority)

            if minimum_drop is None:
                continue

            if wait_drop < minimum_drop:
                continue

            walking = opportunity.get("walking_minutes")

            if walking is None or walking > 15:
                continue

            source_updated_at = opportunity.get(
                "last_updated"
            )

            if not source_updated_at:
                continue

            try:
                source_time = datetime.fromisoformat(
                    source_updated_at.replace(
                        "Z",
                        "+00:00"
                    )
                )

                if source_time.tzinfo is None:
                    source_time = source_time.replace(
                        tzinfo=timezone.utc
                    )

                age_minutes = (
                    current_time - source_time
                ).total_seconds() / 60

            except (ValueError, TypeError):
                continue

            if not 0 <= age_minutes <= 15:
                continue

            name = opportunity["name"]
            park = opportunity["park"]

            key = (
                user_id,
                park,
                name
            )

            last_notification = self.last_notifications.get(
                key
            )

            if last_notification is not None:

                if last_notification.tzinfo is None:
                    last_notification = last_notification.replace(
                        tzinfo=timezone.utc
                    )

                if (
                    current_time - last_notification
                ) < self.cooldown:
                    continue

            notification = {
                "type": "queue_drop",
                "park": park,
                "name": name,
                "priority": priority,
                "previous_wait": previous_wait,
                "current_wait": current_wait,
                "wait_drop": wait_drop,
                "walking_minutes": walking,
                "title": f"Queue drop: {name}",
                "message": (
                    f"{name} dropped from "
                    f"{previous_wait} to "
                    f"{current_wait} minutes. "
                    f"Estimated walk: {walking} minutes."
                ),
                "created_at": current_time.isoformat()
            }

            notifications.append(notification)

            self.last_notifications[key] = current_time

        return notifications


notification_engine = NotificationEngine()