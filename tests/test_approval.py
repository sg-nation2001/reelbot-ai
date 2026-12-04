from reelbot.approval import PlatformApproval, may_publish

def test_requires_explicit_platform_approval():
    approval = PlatformApproval("youtube", True, "admin", "2026-12-04T12:00:00Z")
    assert may_publish("eligible_for_human_review", [approval], "youtube")
    assert not may_publish("eligible_for_human_review", [approval], "instagram")

def test_rejects_unapproved_or_unknown_rights():
    approval = PlatformApproval("youtube", False, "admin", "2026-12-04T12:00:00Z")
    assert not may_publish("eligible_for_human_review", [approval], "youtube")
    approved = PlatformApproval("youtube", True, "admin", "2026-12-04T12:00:00Z")
    assert not may_publish("rejected", [approved], "youtube")
