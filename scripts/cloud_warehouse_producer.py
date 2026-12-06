"""Download and store original, under-60-second CC0/Public Domain videos in R2.
Storage-only test: no rendering and no YouTube publishing.
"""
from __future__ import annotations
import hashlib
import json
import mimetypes
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import requests
from cloud_youtube_publisher import CLOUD_URL, TOKEN, download

HEADERS = {"Authorization": "Bearer " + TOKEN}

def probe(path: Path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-show_entries", "stream=codec_type,width,height", "-of", "json", str(path)],
        capture_output=True, text=True, timeout=45,
    )
    if result.returncode:
        raise ValueError("Downloaded media is not a readable video.")
    data = json.loads(result.stdout)
    duration = float((data.get("format") or {}).get("duration") or 0)
    video = next((x for x in data.get("streams", []) if x.get("codec_type") == "video"), None)
    if not video or duration <= 0 or duration >= 60:
        raise ValueError("Downloaded source is not a valid video under 60 seconds.")
    return duration, int(video.get("width") or 0), int(video.get("height") or 0)

def replenish_review_queue():
    """Find additional short CC0/Public Domain source candidates and save them as pending review.
    This never auto-approves or stores newly discovered media.
    """
    params = {"provider": "all", "limit": "10"}
    response = requests.get(CLOUD_URL + "/api/discover", params=params,
                            headers={"Accept": "application/json"}, timeout=(15, 120))
    response.raise_for_status()
    payload = response.json()
    found = payload.get("items") or []
    saved_count = 0
    skipped = 0
    seen = set()
    for item in found:
        source_url = str(item.get("source_url") or "")
        media_url = str(item.get("media_url") or "")
        license_name = str(item.get("license_name") or "")
        license_url = str(item.get("license_url") or "")
        rights_text = (license_name + " " + license_url).lower()
        duration = float(item.get("duration_seconds") or 0)
        provider = str(item.get("provider") or "").lower()
        is_cc0_pd = ("cc0" in rights_text or "public domain" in rights_text
                     or "creativecommons.org/publicdomain/zero" in rights_text
                     or "creativecommons.org/publicdomain/mark" in rights_text)
        if (not source_url or source_url in seen or not media_url or duration <= 0 or duration >= 60
                or not is_cc0_pd or provider == "youtube"):
            skipped += 1
            continue
        seen.add(source_url)
        body = {
            "title": item.get("title") or "Untitled open-licence video",
            "category": item.get("category") or "uncategorized",
            "source_url": source_url, "media_url": media_url,
            "mime_type": item.get("mime_type") or "video/mp4",
            "creator": item.get("creator") or "",
            "license_name": license_name, "license_url": license_url,
        }
        saved = requests.post(CLOUD_URL + "/api/review", json=body,
                              headers={"Origin": CLOUD_URL, "Accept": "application/json"},
                              timeout=(10, 30))
        if saved.status_code == 200 and saved.json().get("saved"):
            saved_count += 1
        elif saved.status_code == 400 and "already" in saved.text.lower():
            skipped += 1
        else:
            print("DISCOVERY_QUEUE_SAVE_WARNING: HTTP " + str(saved.status_code) + " " + saved.text[:180])
    print(f"DISCOVERY_REPLENISHMENT found={len(found)} pending_candidates_saved={saved_count} skipped={skipped}")
    return saved_count

def main():
    response = requests.get(CLOUD_URL + "/api/warehouse/candidates", headers=HEADERS, timeout=(10, 45))
    response.raise_for_status()
    payload = response.json()
    candidates = payload.get("items") or []
    ready = int(payload.get("ready_count") or 0)
    diagnostics = payload.get("diagnostics") or {}
    print(f"R2 warehouse: {ready}/100 stored; {len(candidates)} storage candidate(s) returned.")
    print("Eligibility diagnostics: " + json.dumps(diagnostics, sort_keys=True))
    stored = 0
    attempted = 0
    failed = 0
    for item in candidates:
        if ready + stored >= 100:
            break
        attempted += 1
        item_id = int(item["id"])
        try:
            media_url = str(item["media_url"])
            suffix = Path(urlparse(media_url).path).suffix.lower()
            if suffix not in (".mp4", ".webm", ".ogv", ".ogg", ".mov", ".m4v"):
                raise ValueError("Unsupported source video file extension.")
            with tempfile.TemporaryDirectory(prefix="reelbot-storage-test-") as td:
                source = Path(td) / ("original" + suffix)
                size = download(media_url, source)
                if size <= 1024 or size > 90 * 1024 * 1024:
                    raise ValueError("Original video must be between 1 KB and 90 MB.")
                duration, width, height = probe(source)
                digest = hashlib.sha256(source.read_bytes()).hexdigest()
                mime = item.get("mime_type") or mimetypes.guess_type(source.name)[0] or "application/octet-stream"
                headers = {
                    **HEADERS, "Content-Type": mime, "Content-Length": str(size),
                    "X-Review-Item-ID": str(item_id),
                    "X-Video-Title": str(item.get("title") or "REELBOT storage test")[:200],
                    "X-Video-Category": str(item.get("category") or "uncategorized")[:80],
                    "X-Content-SHA256": digest, "X-Duration-Seconds": str(duration),
                    "X-Video-Width": str(width), "X-Video-Height": str(height),
                    "X-Video-Extension": suffix.lstrip("."),
                }
                with source.open("rb") as stream:
                    saved = requests.post(CLOUD_URL + "/api/warehouse/store", data=stream,
                                          headers=headers, timeout=(20, 300))
                saved.raise_for_status()
                result = saved.json()
                if not result.get("stored"):
                    raise RuntimeError("R2 did not confirm storage.")
                print(f"R2 STORED original item {item_id}: {size} bytes, {duration:.2f}s, sha256={digest}")
                stored += 1
        except Exception as exc:
            failed += 1
            print(f"STORAGE_FAILURE item={item_id}: {type(exc).__name__}: {str(exc)[:300]}")
    final_count = ready + stored
    print(f"WAREHOUSE_RUN_SUMMARY stored_before={ready} stored_now={stored} stored_total={final_count}/100 attempted={attempted} failed={failed}")
    if final_count >= 100:
        print("WAREHOUSE_TARGET_REACHED: 100 original videos are confirmed in R2.")
        return 0
    if not candidates:
        print("WAREHOUSE_WAITING: no eligible approved candidates in the queue.")
        try:
            added = replenish_review_queue()
            if added:
                print(f"WAREHOUSE_NEEDS_REVIEW: {added} new CC0/Public Domain candidates were added as PENDING. Approve eligible items in the review queue; they will then be stored automatically.")
            else:
                print("WAREHOUSE_NEEDS_REVIEW: discovery found no new qualifying CC0/Public Domain candidates. Check provider availability and review queue.")
        except Exception as exc:
            print(f"DISCOVERY_REPLENISHMENT_FAILED: {type(exc).__name__}: {str(exc)[:240]}")
        return 0
    if failed:
        print(f"WAREHOUSE_INCOMPLETE: {100-final_count} slot(s) remain; {failed} candidate(s) failed storage. The next scheduled run will retry candidates not yet stored.")
        return 3
    print(f"WAREHOUSE_INCOMPLETE: {100-final_count} slot(s) remain; only {attempted} eligible candidate(s) were available in this run.")
    return 2

if __name__ == "__main__":
    raise SystemExit(main())
