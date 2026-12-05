"""Minute-level scheduling helpers for REELBOT AI."""
from datetime import date

WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def _clock_minutes(value):
    hour, minute = value.split(":")
    return int(hour) * 60 + int(minute)


def calculate_daily_slots(settings, local_date):
    """Return deterministic local HH:MM slots for an enabled day."""
    days = settings.get("active_days") or list(WEEKDAYS)
    if WEEKDAYS[local_date.weekday()] not in days:
        return []
    start = _clock_minutes(settings.get("window_start", "09:00"))
    end = _clock_minutes(settings.get("window_end", "21:00"))
    if end <= start:
        return []
    limit = max(1, min(100, int(settings.get("daily_limit", 2))))
    style = settings.get("schedule_style", "evenly")
    if style == "interval":
        every = max(1, int(settings.get("interval_value", 60)))
        unit = settings.get("interval_unit", "minutes")
        step = every * (60 if unit == "hours" else 1)
        minutes = list(range(start, end + 1, step))[:limit]
    else:
        if limit == 1:
            minutes = [(start + end) // 2]
        else:
            span = end - start
            minutes = [start + ((span * index + (limit - 1) // 2) // (limit - 1)) for index in range(limit)]
    return [f"{minute // 60:02d}:{minute % 60:02d}" for minute in minutes]
