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
