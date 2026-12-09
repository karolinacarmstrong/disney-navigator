from datetime import datetime

def availability_bonus(
        current_time,
        end_time
):

    now = datetime.strptime(
        current_time,
        "%H:%M"
    )

    closes = datetime.strptime(
        end_time,
        "%H:%M"
    )

    minutes = (
        closes - now
    ).total_seconds() / 60

    if 0 <= minutes <= 15:
        return 150

    if 15 < minutes <= 30:
        return 100

    if 30 < minutes <= 60:
        return 50

    return 0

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


def walking_bonus(minutes):

    if minutes <= 2:
        return 60

    if minutes <= 5:
        return 40

    if minutes <= 10:
        return 20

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


def character_bonus(priority):

    if priority == 1:
        return 100

    if priority == 2:
        return 60

    return 20


def visa_bonus():

    return 70

def category_bonus(item_type):

    mapping = {
        "ride": 0,
        "show": 10,
        "character": 20,
        "visa": 30,
        "special": 15
    }

    return mapping.get(
        item_type,
        0
    )

    score += category_bonus(
    item["type"]
)

def type_bonus(item_type):

    bonuses = {
        "character": 80,
        "special": 40,
        "show": 20,
        "ride": 0,
        "attraction": 0,
        "visa": 25
    }

    return bonuses.get(
        item_type,
        0
    )

def type_bonus(item_type):

    bonuses = {
        "character": 80,
        "special": 40,
        "show": 20,
        "ride": 0,
        "attraction": 0,
        "visa": 25
    }

    return bonuses.get(
        item_type,
        0
    )


def wait_time_score(wait_time):
    """
    Converts a valid ride wait time into a score from 0 to 100.
    Returns None when wait time is unavailable.
    """

    if wait_time is None:
        return None

    try:
        wait_time = float(wait_time)
    except (TypeError, ValueError):
        return None

    if wait_time < 0:
        return None

    if wait_time <= 15:
        return 100
    elif wait_time <= 25:
        return 90
    elif wait_time <= 35:
        return 75
    elif wait_time <= 45:
        return 60
    elif wait_time <= 55:
        return 40
    elif wait_time <= 70:
        return 20
    else:
        return 0
