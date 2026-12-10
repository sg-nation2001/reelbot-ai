"""Central, conservative quota policy for REELBOT.

The policy consumes measured Cloudflare usage where available and keeps the
AI inference-call safeguard separate from actual Workers AI neuron analytics.
It never treats an unavailable metric as zero.
"""
from __future__ import annotations

from typing import Any

WARNING_PERCENT = 70.0
PAUSE_NONESSENTIAL_PERCENT = 85.0
EMERGENCY_PAUSE_PERCENT = 95.0
HARD_STOP_PERCENT = 100.0
PUBLISHING_RESERVE_PERCENT = 15.0

# Workers Free plan baseline budgets. These are guard presets, not claims about
# the account's current plan; operators can override them in Worker variables.
FREE_PLAN_LIMITS = {
    "worker_requests": 100_000,
    "d1_rows_read": 5_000_000,
    "d1_rows_written": 100_000,
    "d1_storage_bytes": 500 * 1024**2,
    "workers_ai_neurons": 10_000,
    "r2_storage_bytes": 10 * 1024**3,
}

NONESSENTIAL_OPERATIONS = {
    "discovery",
    "comedy_ai",
    "warehouse_fill",
    "warehouse_store",
    "background_audit",
}
ESSENTIAL_OPERATIONS = {
    "scheduled_publish",
    "youtube_verify",
    "r2_cleanup",
}
CONTROL_OPERATIONS = {"quota_read", "owner_control"}


def usage_percent(used: int | float, limit: int | float) -> float | None:
    """Return a safe percentage; unavailable or invalid limits remain unknown."""
    try:
        used_value = max(0.0, float(used))
        limit_value = float(limit)
    except (TypeError, ValueError):
        return None
    if limit_value <= 0:
        return None
    return round((used_value / limit_value) * 100.0, 2)


def quota_level(percent: float | None) -> str:
    """Map usage to the four owner-visible protection levels."""
    if percent is None:
        return "unknown"
    if percent >= HARD_STOP_PERCENT:
        return "blocked"
    if percent >= EMERGENCY_PAUSE_PERCENT:
        return "emergency_pause"
    if percent >= PAUSE_NONESSENTIAL_PERCENT:
        return "pause_nonessential"
    if percent >= WARNING_PERCENT:
        return "warning"
    return "normal"


def resource_status(
    name: str,
    used: int | float | None,
    limit: int | float,
    unit: str,
    source: str,
) -> dict[str, Any]:
    """Create a display-safe resource snapshot without inventing missing usage."""
    percent = usage_percent(used, limit) if used is not None else None
    return {
        "name": name,
        "used": used,
        "limit": limit,
        "unit": unit,
        "percent": percent,
        "level": quota_level(percent),
        "source": source,
        "available": percent is not None,
    }


def highest_level(resources: list[dict[str, Any]]) -> str:
    """Return the strongest known warning, while preserving unknown telemetry."""
    rank = {
        "normal": 0,
        "warning": 1,
        "pause_nonessential": 2,
        "emergency_pause": 3,
        "blocked": 4,
        "unknown": -1,
    }
    known = [str(item.get("level") or "unknown") for item in resources]
    return max(known, key=lambda item: rank.get(item, -1), default="unknown")


def operation_decision(
    percent: float | None,
    operation: str,
    telemetry_available: bool = True,
) -> dict[str, Any]:
    """Decide whether a task may consume quota.

    Nonessential activity stops at 85%. Scheduled publishing and clean-up may
    use the protected final 15% reserve, but no resource-consuming operation
    is permitted at or above 100%.
    """
    if operation in CONTROL_OPERATIONS:
        return {"allowed": True, "level": quota_level(percent), "uses_reserve": False,
                "reason": "Owner control and quota inspection remain available."}

    level = quota_level(percent)
    if percent is not None and percent >= HARD_STOP_PERCENT:
        return {"allowed": False, "level": level, "uses_reserve": False,
                "reason": "The configured resource budget is exhausted; resource-consuming work is blocked."}

    if operation in ESSENTIAL_OPERATIONS:
        return {"allowed": True, "level": level,
                "uses_reserve": bool(percent is not None and percent >= PAUSE_NONESSENTIAL_PERCENT),
                "reason": "Essential scheduled publishing and recovery retain the protected reserve."}

    if operation in NONESSENTIAL_OPERATIONS:
        if percent is None and not telemetry_available:
            return {"allowed": False, "level": "unknown", "uses_reserve": False,
                    "reason": "Quota telemetry is unavailable; nonessential work is paused rather than running blind."}
        if percent is not None and percent >= PAUSE_NONESSENTIAL_PERCENT:
            return {"allowed": False, "level": level, "uses_reserve": False,
                    "reason": "Nonessential work is paused at 85% to protect scheduled publishing."}

    return {"allowed": True, "level": level, "uses_reserve": False,
            "reason": "The operation is within its configured quota budget."}


def summarize_resources(resources: list[dict[str, Any]]) -> dict[str, Any]:
    """Return a compact dashboard-level state."""
    level = highest_level(resources)
    return {
        "level": level,
        "warning_percent": WARNING_PERCENT,
        "pause_nonessential_percent": PAUSE_NONESSENTIAL_PERCENT,
        "emergency_pause_percent": EMERGENCY_PAUSE_PERCENT,
        "hard_stop_percent": HARD_STOP_PERCENT,
        "publishing_reserve_percent": PUBLISHING_RESERVE_PERCENT,
        "resources": resources,
    }
