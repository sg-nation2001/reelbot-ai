"""Explicit, bounded import of manually approved Wikimedia Commons videos.

This does not grant rights. It only fetches media after the owner has recorded
an approval decision in the local review queue.
"""
from __future__ import annotations

import os
import re
import uuid
from pathlib import Path
from urllib.parse import urlparse

import requests

ALLOWED_HOSTS = {"upload.wikimedia.org", "archive.org", "www.archive.org"}
MAX_BYTES = 100 * 1024 * 1024
VIDEO_EXTENSIONS = {".webm", ".ogv", ".ogg", ".mp4", ".m4v", ".mov"}
DEFAULT_IMPORT_DIR = os.getenv("REELBOT_IMPORT_DIR", "data/imports")


def _validate_url(url: str) -> str:
    parsed = urlparse(url or "")
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError("Only HTTPS media URLs hosted on upload.wikimedia.org or approved Internet Archive domains can be imported.")
    if parsed.username or parsed.password or parsed.port:
        raise ValueError("Media URL contains unsupported authority information.")
    suffix = Path(parsed.path).suffix.lower()
    if suffix not in VIDEO_EXTENSIONS:
        raise ValueError("The media URL does not have a supported video extension.")
    return suffix


def import_approved_video(item: dict, output_dir: str = DEFAULT_IMPORT_DIR, session=requests) -> dict:
    """Download a bounded copy of a queue item only after manual review approval."""
    if not item or item.get("review_status") != "approved":
        raise ValueError("This candidate has not been approved in the review queue.")
    if item.get("rights_status") != "eligible_for_human_review":
        raise ValueError("The source licence did not pass preliminary rights triage.")
    if not item.get("audio_rights_verified") or not item.get("third_party_rights_verified"):
        raise ValueError("Audio and third-party rights must be marked as reviewed first.")
    if not item.get("license_url"):
        raise ValueError("A source licence URL is required.")
    media_url = item.get("media_url") or ""
    suffix = _validate_url(media_url)

    response = session.get(media_url, stream=True, timeout=(10, 30), allow_redirects=False,
                            headers={"User-Agent": "REELBOT-AI/0.6 (approved media import)"})
    response.raise_for_status()
    if response.is_redirect:
        raise ValueError("Redirected media URLs are not accepted. Re-check the source page.")
    content_type = (response.headers.get("Content-Type") or "").split(";", 1)[0].lower()
    if content_type and not content_type.startswith("video/") and content_type != "application/octet-stream":
        raise ValueError("The source did not return a video content type.")
    length = response.headers.get("Content-Length")
    if length and int(length) > MAX_BYTES:
        raise ValueError("Video exceeds the 100 MB import limit.")

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / (uuid.uuid4().hex + suffix)
    total = 0
    try:
        with destination.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 256):
                if not chunk:
                    continue
                total += len(chunk)
                if total > MAX_BYTES:
                    raise ValueError("Video exceeded the 100 MB import limit while downloading.")
                handle.write(chunk)
        if total == 0:
            raise ValueError("The source returned an empty video file.")
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    finally:
        response.close()

    return {
        "item_id": item["id"],
        "saved_path": str(destination),
        "bytes": total,
        "source_url": item["source_url"],
        "notice": "Local copy imported after manual review. This is not a legal clearance or publishing action.",
    }
