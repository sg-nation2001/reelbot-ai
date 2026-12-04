"""Fail-closed publishing preparation.

No platform upload occurs here. Platform credentials and explicit per-platform
approval are required before a real publisher adapter can be enabled.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

SUPPORTED_PLATFORMS = {"youtube", "instagram", "tiktok"}


@dataclass(frozen=True)
class PublishRequest:
    platform: str
    title: str
    description: str = ""
    visibility: str = "private"


def validate_publish_request(request: PublishRequest) -> list[str]:
    errors: list[str] = []
    platform = request.platform.strip().lower()
    if platform not in SUPPORTED_PLATFORMS:
        errors.append("Unsupported platform.")
    if not request.title.strip():
        errors.append("A title is required.")
    if len(request.title) > 100:
        errors.append("Title must be 100 characters or fewer.")
    if len(request.description) > 5000:
        errors.append("Description must be 5000 characters or fewer.")
    if request.visibility not in {"private", "unlisted", "public"}:
        errors.append("Visibility must be private, unlisted, or public.")
    return errors


def prepare_publish(item: dict, request: PublishRequest, platform_approved: bool) -> dict:
    """Prepare only; deliberately never contacts a social platform."""
    errors = validate_publish_request(request)
    if not item or item.get("review_status") != "approved":
        errors.append("Video must pass human review first.")
    if not item or item.get("rights_status") != "eligible_for_human_review":
        errors.append("Rights evidence is not eligible for human review.")
    if not item or not item.get("audio_rights_verified"):
        errors.append("Audio/music rights have not been verified.")
    if not item or not item.get("third_party_rights_verified"):
        errors.append("Third-party/privacy rights have not been verified.")
    if not item or not item.get("license_url"):
        errors.append("A source licence or permission evidence URL is required.")
    if not platform_approved:
        errors.append(f"Explicit {request.platform} publication approval is required.")
    return {
        "ready": not errors,
        "platform": request.platform.lower(),
        "status": "prepared_not_published" if not errors else "blocked",
        "errors": errors,
        "requires_platform_oauth": True,
        "uploaded": False,
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "notice": "This workflow does not upload or publish media.",
    }
