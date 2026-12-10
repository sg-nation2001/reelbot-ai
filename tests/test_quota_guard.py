from cloudflare.quota_guard import (
    operation_decision,
    quota_level,
    resource_status,
    summarize_resources,
    usage_percent,
)


def test_threshold_boundaries_are_exact():
    assert quota_level(69.99) == "normal"
    assert quota_level(70) == "warning"
    assert quota_level(84.99) == "warning"
    assert quota_level(85) == "pause_nonessential"
    assert quota_level(94.99) == "pause_nonessential"
    assert quota_level(95) == "emergency_pause"
    assert quota_level(99.99) == "emergency_pause"
    assert quota_level(100) == "blocked"


def test_unknown_usage_is_not_reported_as_zero():
    assert usage_percent(None, 100) is None
    assert usage_percent(100, 0) is None
    assert quota_level(None) == "unknown"


def test_nonessential_work_stops_at_85_percent():
    assert operation_decision(84.99, "comedy_ai")["allowed"] is True
    assert operation_decision(85, "comedy_ai")["allowed"] is False
    assert operation_decision(95, "warehouse_store")["allowed"] is False


def test_publisher_uses_reserved_allowance_but_hard_stops_at_100():
    normal = operation_decision(90, "scheduled_publish")
    emergency = operation_decision(97, "scheduled_publish")
    exhausted = operation_decision(100, "scheduled_publish")
    assert normal["allowed"] is True
    assert normal["uses_reserve"] is True
    assert emergency["allowed"] is True
    assert emergency["uses_reserve"] is True
    assert exhausted["allowed"] is False


def test_owner_controls_remain_available_at_hard_stop():
    assert operation_decision(100, "quota_read")["allowed"] is True
    assert operation_decision(100, "owner_control")["allowed"] is True


def test_resource_snapshot_keeps_source_and_units():
    resource = resource_status("D1 rows read", 4_000_000, 5_000_000, "rows/day", "Cloudflare Analytics")
    assert resource["percent"] == 80
    assert resource["level"] == "warning"
    assert resource["source"] == "Cloudflare Analytics"
    assert summarize_resources([resource])["level"] == "warning"



def test_unknown_telemetry_fails_closed_for_nonessential_work():
    result = operation_decision(None, "discovery", telemetry_available=False)
    assert result["allowed"] is False
    assert result["level"] == "unknown"


def test_account_usage_at_100_blocks_all_resource_consumption():
    for operation in ("discovery", "comedy_ai", "warehouse_fill", "warehouse_store", "scheduled_publish"):
        assert operation_decision(100, operation)["allowed"] is False


def test_free_plan_d1_database_storage_guard_uses_500_mb():
    from cloudflare.quota_guard import FREE_PLAN_LIMITS

    assert FREE_PLAN_LIMITS["d1_storage_bytes"] == 500 * 1024**2


def test_missing_quota_telemetry_blocks_nonessential_jobs_and_publishing():
    for operation in ("discovery", "comedy_ai", "warehouse_fill", "warehouse_store", "scheduled_publish"):
        decision = operation_decision(None, operation, telemetry_available=False)
        assert decision["allowed"] is False
        assert decision["level"] == "unknown"
