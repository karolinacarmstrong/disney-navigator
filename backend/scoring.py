def priority_score(priority):

    mapping = {
        1: 100,
        2: 60,
        3: 20
    }

    return mapping.get(priority, 0)


def area_bonus(
        current_area,
        item_area
):
    if current_area == item_area:
        return 50

    return 0

from datetime import datetime
def show_bonus(
        current_time,
        show_time
):

    now = datetime.strptime(
        current_time,
        "%H:%M"
    )

    show = datetime.strptime(
        show_time,
        "%H:%M"
    )

    minutes = (
        show - now
    ).total_seconds() / 60

    if 0 <= minutes <= 15:

        return 120

    if 15 < minutes <= 30:

        return 80

    if 30 < minutes <= 60:

        return 40

    return 0

from datetime import datetime

def priority_score(priority):

    mapping = {
        1: 100,
        2: 60,
        3: 20
    }

    return mapping.get(priority, 0)


def area_bonus(
        current_area,
        item_area):

    if current_area == item_area:
        return 50

    return 0


def show_bonus(
        current_time,
        show_time):

    now = datetime.strptime(
        current_time,
        "%H:%M"
    )

    show = datetime.strptime(
        show_time,
        "%H:%M"
    )

    minutes = (
        show - now
    ).total_seconds() / 60

    if 0 <= minutes <= 15:
        return 120

    if 15 < minutes <= 30:
        return 80

    if 30 < minutes <= 60:
        return 40

    return 0