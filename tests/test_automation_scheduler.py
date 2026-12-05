from datetime import date

from cloudflare.automation_scheduler import calculate_daily_slots


def base_settings(**overrides):
    settings = {
        "active_days": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
        "window_start": "09:00",
        "window_end": "21:00",
        "daily_limit": 4,
        "schedule_style": "evenly",
        "interval_value": 60,
        "interval_unit": "minutes",
    }
    settings.update(overrides)
    return settings


def test_evenly_distributes_daily_video_target():
    slots = calculate_daily_slots(base_settings(), date(2026, 12, 7))
    assert slots == ["09:00", "13:00", "17:00", "21:00"]


def test_interval_schedule_is_capped_by_daily_target():
    settings = base_settings(schedule_style="interval", interval_value=30, interval_unit="minutes", daily_limit=3)
    assert calculate_daily_slots(settings, date(2026, 12, 7)) == ["09:00", "09:30", "10:00"]


def test_inactive_weekday_has_no_slots():
    settings = base_settings(active_days=["sat", "sun"])
    assert calculate_daily_slots(settings, date(2026, 12, 7)) == []


def test_single_daily_upload_is_centered_in_window():
    assert calculate_daily_slots(base_settings(daily_limit=1), date(2026, 12, 7)) == ["15:00"]


def test_supports_one_hundred_evenly_spaced_daily_slots():
    slots = calculate_daily_slots(base_settings(window_start="00:00", window_end="23:59", daily_limit=100), date(2026, 12, 7))
    assert len(slots) == 100
    assert len(set(slots)) == 100
    assert slots[0] == "00:00"
    assert slots[-1] == "23:59"
