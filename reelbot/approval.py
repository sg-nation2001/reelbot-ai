"""Explicit human approval gate for future platform publishing."""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

@dataclass(frozen=True)
class PlatformApproval:
    platform: str
    approved: bool
    approved_by: str
    approved_at: str

def may_publish(rights_status: str, approvals: Iterable[PlatformApproval], platform: str) -> bool:
    """Fail closed: require reviewable rights and an explicit approval for this platform."""
    if rights_status != "eligible_for_human_review":
        return False
    matching = [a for a in approvals if a.platform.lower() == platform.lower()]
    if len(matching) != 1:
        return False
    approval = matching[0]
    if not approval.approved or not approval.approved_by.strip():
        return False
    try:
        datetime.fromisoformat(approval.approved_at.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return False
    return True
