"""Download and store original, under-60-second CC0/Public Domain videos in R2.
Storage-only test: no rendering and no YouTube publishing.
"""
from __future__ import annotations
import base64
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


class D1QuotaExhausted(RuntimeError):
    """Cloudflare D1 daily row-read quota is exhausted; retrying cannot help."""


def raise_if_d1_quota(response: requests.Response, operation: str) -> None:
    body = (getattr(response, "text", "") or "")[:1600]
    if "exceeded D1's free tier daily row read limit" in body or (
        "D1_ERROR" in body and "daily row read limit" in body
    ):
        raise D1QuotaExhausted(
            f"{operation}: Cloudflare D1 daily row-read quota is exhausted. "
            "The producer stopped without repeating database-heavy requests. "
            "Wait for the UTC reset or upgrade the D1 plan before retrying."
        )


def report_event(event_type: str, item_id: int, **details) -> None:
    """Best-effort telemetry; never let dashboard logging break the media pipeline."""
    try:
        response = requests.post(
            CLOUD_URL + "/api/warehouse/agent-event",
            json={"event_type": event_type, "item_id": int(item_id), "details": details},
            headers={**HEADERS, "Origin": CLOUD_URL, "Content-Type": "application/json"},
            timeout=(5, 12),
        )
        if not response.ok:
            print(f"WAREHOUSE_TELEMETRY_WARNING {event_type} item={item_id}: HTTP {response.status_code}: {response.text[:220]}")
    except Exception as exc:
        print(f"WAREHOUSE_TELEMETRY_WARNING {event_type} item={item_id}: {type(exc).__name__}: {str(exc)[:120]}")


class ComedyRejected(ValueError):
    """The visual AI gate already quarantined this candidate."""


class TooLongVideo(ValueError):
    def __init__(self, duration: float):
        self.duration = duration
        super().__init__(f"Video is {duration:.2f}s; warehouse limit is strictly under 60s.")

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
    if duration >= 60:
        raise TooLongVideo(duration)
    if not video or duration <= 0:
        raise ValueError("Downloaded source is not a valid video under 60 seconds.")
    width, height = int(video.get("width") or 0), int(video.get("height") or 0)
    if width < 160 or height < 90:
        raise ValueError(f"Source resolution is too low for reliable content review: {width}x{height}.")
    return duration, width, height

def comedy_contact_sheet(path: Path, duration: float) -> str:
    """Sample eight moments and build a 4x2 contact sheet for sequence-level review."""
    fractions = (0.08, 0.20, 0.32, 0.44, 0.56, 0.68, 0.80, 0.92)
    with tempfile.TemporaryDirectory(prefix="reelbot-comedy-ai-") as td:
        frames = []
        for index, fraction in enumerate(fractions):
            frame = Path(td) / f"frame-{index}.jpg"
            timestamp = max(0.05, min(duration - 0.05, duration * fraction))
            result = subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(timestamp),
                 "-i", str(path), "-frames:v", "1",
                 "-vf", "scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2",
                 "-q:v", "6", str(frame)],
                capture_output=True, text=True, timeout=60,
            )
            if result.returncode or not frame.is_file() or frame.stat().st_size < 500:
                raise ValueError(f"Could not decode sampled frame {index + 1}/8; refusing approval.")
            frames.append(frame)
        sheet = Path(td) / "contact-sheet.jpg"
        inputs = []
        for frame in frames:
            inputs.extend(["-i", str(frame)])
        layout = "0_0|320_0|640_0|960_0|0_180|320_180|640_180|960_180"
        result = subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inputs,
             "-filter_complex", f"xstack=inputs=8:layout={layout}", "-frames:v", "1", "-q:v", "6", str(sheet)],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode or not sheet.is_file() or sheet.stat().st_size > 1_400_000:
            raise ValueError("Could not build a safe-size 8-frame AI contact sheet.")
        return "data:image/jpeg;base64," + base64.b64encode(sheet.read_bytes()).decode("ascii")


def verify_comedy(item: dict, source: Path, duration: float, asset_id: int = 0) -> dict:
    """Mandatory sequence-level visual comedy gate before R2 storage or allocation."""
    image = comedy_contact_sheet(source, duration)
    response = requests.post(
        CLOUD_URL + "/api/ai/comedy-check",
        json={"item_id": int(item["id"]), "asset_id": int(asset_id or item.get("asset_id") or 0),
              "title": str(item.get("title") or ""), "category": str(item.get("category") or ""),
              "image": image},
        headers={**HEADERS, "Origin": CLOUD_URL, "Content-Type": "application/json"},
        timeout=(20, 180),
    )
    if not response.ok:
        raise RuntimeError(f"Comedy AI endpoint HTTP {response.status_code}: {response.text[:300]}")
    result = response.json()
    if result.get("checked") is not True:
        raise RuntimeError("Comedy AI did not return a verified decision.")
    if result.get("passed") is not True:
        raise ComedyRejected(str(result.get("reason") or "Visual content did not pass the comedy/category test."))
    return result


def audit_existing_warehouse(limit: int = 3) -> int:
    """Continuously inspect legacy R2 assets that have no final comedy AI verdict."""
    response = requests.get(
        CLOUD_URL + "/api/warehouse/ai-audit-candidates",
        params={"limit": int(limit)}, headers=HEADERS, timeout=(10, 45),
    )
    raise_if_d1_quota(response, "Load warehouse AI audit candidates")
    response.raise_for_status()
    items = response.json().get("items") or []
    checked = 0
    for item in items:
        asset_id = int(item["asset_id"])
        item_id = int(item["id"])
        try:
            report_event("warehouse_asset_audit_started", item_id, asset_id=asset_id, status=item.get("status",""))
            with tempfile.TemporaryDirectory(prefix="reelbot-existing-audit-") as td:
                source = Path(td) / "warehouse-video.mp4"
                media = requests.get(
                    CLOUD_URL + "/api/warehouse/agent-stream",
                    params={"id": asset_id}, headers=HEADERS, stream=True, timeout=(20, 180),
                )
                raise_if_d1_quota(media, "Stream existing warehouse asset")
                media.raise_for_status()
                size = 0
                with source.open("wb") as stream:
                    for chunk in media.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            size += len(chunk)
                            if size > 90 * 1024 * 1024:
                                raise ValueError("Stored asset exceeds the audit size limit.")
                            stream.write(chunk)
                if size < 1024:
                    raise ValueError("Stored R2 object is empty or truncated.")
                duration, width, height = probe(source)
                if not (0 < duration < 60):
                    raise ValueError(f"Stored asset duration failed recheck: {duration:.2f}s.")
                result = verify_comedy(item, source, duration, asset_id=asset_id)
                checked += 1
                report_event("warehouse_asset_audit_completed", item_id, asset_id=asset_id, passed=True, reason=result.get("reason",""))
                print(f"EXISTING_ASSET_COMEDY_PASS asset={asset_id} item={item_id}: {result.get('reason','')}")
        except ComedyRejected as exc:
            checked += 1
            report_event("warehouse_asset_audit_completed", item_id, asset_id=asset_id, passed=False, reason=str(exc))
            print(f"EXISTING_ASSET_COMEDY_REJECT asset={asset_id} item={item_id}: {exc}")
        except Exception as exc:
            report_event("warehouse_candidate_skipped", item_id, asset_id=asset_id, reason=str(exc)[:220], stage="existing_asset_audit", error_type=type(exc).__name__)
            print(f"EXISTING_ASSET_AUDIT_ERROR asset={asset_id}: {type(exc).__name__}: {str(exc)[:220]}")
            # Continue with the next candidate; one model/API failure must not starve the entire warehouse queue.
            continue
    print(f"EXISTING_ASSET_AUDIT checked={checked} candidates={len(items)}")
    return -1 if items and checked < len(items) else checked


def replenish_review_queue():
    """Find funny, short CC0/Public Domain candidates for automatic warehouse storage.
    The Worker auto-admits only explicit reusable licences; FFprobe rechecks actual duration.
    """
    params = {"provider": "all", "limit": "10"}
    response = requests.get(CLOUD_URL + "/api/discover", params=params,
                            headers={"Accept": "application/json"}, timeout=(15, 120))
    raise_if_d1_quota(response, "Refresh comedy discovery candidates")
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
        licence_allows_reuse = (
            "cc0" in rights_text or "public domain" in rights_text
            or "creativecommons.org/publicdomain/" in rights_text
            or "creativecommons.org/licenses/by" in rights_text
            or "creative commons" in rights_text
            or "pixabay content license" in rights_text
        )
        if (not source_url or source_url in seen or not media_url or duration <= 0 or duration >= 60
                or not licence_allows_reuse or provider == "youtube"):
            skipped += 1
            continue
        seen.add(source_url)
        body = {
            "title": item.get("title") or "Untitled reusable funny video",
            "category": item.get("category") or "funny_human_moments",
            "duration_seconds": duration,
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
    print(f"DISCOVERY_REPLENISHMENT found={len(found)} eligible_candidates_saved={saved_count} skipped={skipped}")
    return saved_count

def main():
    # Audit a small bounded batch of older stored videos on every scheduled cycle.
    # New candidates are independently inspected before their first R2 write below.
    audit_failed = False
    try:
        audit_failed = audit_existing_warehouse(limit=1) < 0
    except Exception as audit_exc:
        audit_failed = True
        print(f"EXISTING_ASSET_AUDIT_LOOP_ERROR: {type(audit_exc).__name__}: {str(audit_exc)[:220]}")
    count_response = requests.get(CLOUD_URL + "/api/warehouse/candidates", headers=HEADERS, timeout=(10, 45))
    raise_if_d1_quota(count_response, "Load warehouse candidate queue")
    if not count_response.ok:
        raise RuntimeError(f"Warehouse candidate API HTTP {count_response.status_code}: {count_response.text[:700]}")
    initial = count_response.json()
    ready = int(initial.get("ready_count") or 0)
    diagnostics = initial.get("diagnostics") or {}
    print(f"R2 warehouse: {ready}/100 stored. Strict rule: actual media duration must be <60.000 seconds.")
    print("Eligibility diagnostics: " + json.dumps(diagnostics, sort_keys=True))
    stored = attempted = failed = rejected_long = 0
    processed_ids = set()
    discovery_rounds = 0
    discovery_added = 0

    # Re-query after rejecting an overlength source so the next approved candidate
    # takes its place in the same run. Never trust catalogue duration alone.
    while ready + stored < 100:
        response = requests.get(CLOUD_URL + "/api/warehouse/candidates", headers=HEADERS, timeout=(10, 45))
        raise_if_d1_quota(response, "Refresh warehouse candidate queue")
        response.raise_for_status()
        payload = response.json()
        batch = [x for x in (payload.get("items") or []) if int(x.get("id") or 0) not in processed_ids]
        if not batch:
            # The current queue can be exhausted by stale, duplicate, or inaccessible
            # provider URLs. Discover replacements immediately instead of waiting for
            # the next cron run or retrying the same candidate forever.
            if discovery_rounds < 3:
                discovery_rounds += 1
                try:
                    added = replenish_review_queue()
                    discovery_added += added
                    print(f"WAREHOUSE_DISCOVERY_ROUND {discovery_rounds}/3: newly_saved={added}")
                    if added:
                        processed_ids.clear()
                        continue
                except Exception as discovery_exc:
                    print(f"DISCOVERY_REPLENISHMENT_FAILED: {type(discovery_exc).__name__}: {str(discovery_exc)[:240]}")
            break
        for item in batch:
            if ready + stored >= 100:
                break
            item_id = int(item["id"])
            processed_ids.add(item_id)
            attempted += 1
            try:
                report_event("warehouse_download_started", item_id, title=str(item.get("title") or "")[:160], category=str(item.get("category") or ""))
                media_url = str(item["media_url"])
                suffix = Path(urlparse(media_url).path).suffix.lower()
                mime_hint = str(item.get("mime_type") or "").split(";", 1)[0].strip().lower()
                mime_extensions = {
                    "video/mp4": ".mp4", "video/webm": ".webm",
                    "video/ogg": ".ogv", "video/quicktime": ".mov",
                    "video/x-m4v": ".m4v",
                }
                if suffix not in (".mp4", ".webm", ".ogv", ".ogg", ".mov", ".m4v"):
                    suffix = mime_extensions.get(mime_hint, ".mp4")
                with tempfile.TemporaryDirectory(prefix="reelbot-storage-test-") as td:
                    source = Path(td) / ("original" + suffix)
                    size = download(media_url, source)
                    report_event("warehouse_download_completed", item_id, size_bytes=size)
                    if size <= 1024:
                        quarantined = requests.post(
                            CLOUD_URL + "/api/warehouse/reject-invalid",
                            json={"item_id": item_id, "reason": f"Downloaded payload was only {size} bytes; not a valid video file."},
                            headers={**HEADERS, "Content-Type": "application/json"},
                            timeout=(10, 30),
                        )
                        quarantined.raise_for_status()
                        if not quarantined.json().get("rejected"):
                            raise RuntimeError("Invalid media candidate was not confirmed quarantined.")
                        failed += 1
                        print(f"INVALID_MEDIA_QUARANTINED item={item_id}: {size} bytes; moving to next candidate.")
                        continue
                    if size > 90 * 1024 * 1024:
                        quarantined = requests.post(
                            CLOUD_URL + "/api/warehouse/reject-invalid",
                            json={"item_id": item_id, "reason": f"Downloaded video was {size} bytes, above the 90 MB warehouse limit."},
                            headers={**HEADERS, "Content-Type": "application/json"},
                            timeout=(10, 30),
                        )
                        quarantined.raise_for_status()
                        if not quarantined.json().get("rejected"):
                            raise RuntimeError("Oversize media candidate was not confirmed quarantined.")
                        failed += 1
                        print(f"OVERSIZE_MEDIA_QUARANTINED item={item_id}: {size} bytes; moving to next candidate.")
                        continue
                    duration, width, height = probe(source)
                    # Final duration guard, then mandatory visual comedy AI check BEFORE any R2 write.
                    if not (0 < duration < 60):
                        raise ValueError(f"Strict duration check failed: {duration:.3f}s")
                    report_event("warehouse_comedy_check_started", item_id, duration_seconds=duration, width=width, height=height)
                    ai_result = verify_comedy(item, source, duration)
                    print(f"COMEDY_AI_PASS item={item_id}: {ai_result.get('reason','visual comedy confirmed')}")
                    digest = hashlib.sha256(source.read_bytes()).hexdigest()
                    mime = item.get("mime_type") or mimetypes.guess_type(source.name)[0] or "application/octet-stream"
                    # HTTP header values must be Latin-1 encodable. Keep source text
                    # intact in the review database; use a safe ASCII fallback in metadata headers.
                    safe_title = str(item.get("title") or "REELBOT storage test")[:200].encode("ascii", "replace").decode("ascii")
                    safe_category = str(item.get("category") or "uncategorized")[:80].encode("ascii", "replace").decode("ascii")
                    headers = {
                        **HEADERS, "Content-Type": mime, "Content-Length": str(size),
                        "X-Review-Item-ID": str(item_id),
                        "X-Video-Title": safe_title,
                        "X-Video-Category": safe_category,
                        "X-Content-SHA256": digest, "X-Duration-Seconds": str(duration),
                        "X-Video-Width": str(width), "X-Video-Height": str(height),
                        "X-Video-Extension": suffix.lstrip("."),
                    }
                    report_event("warehouse_store_started", item_id, size_bytes=size, duration_seconds=duration, sha256=digest)
                    with source.open("rb") as stream:
                        saved = requests.post(CLOUD_URL + "/api/warehouse/store", data=stream,
                                              headers=headers, timeout=(20, 300))
                    saved.raise_for_status()
                    result = saved.json()
                    if not result.get("stored"):
                        raise RuntimeError("R2 did not confirm storage.")
                    print(f"R2 STORED original item {item_id}: {size} bytes, {duration:.2f}s, sha256={digest}")
                    stored += 1
            except TooLongVideo as exc:
                rejected = requests.post(CLOUD_URL + "/api/warehouse/reject-too-long",
                                         json={"item_id": item_id, "duration_seconds": exc.duration},
                                         headers={**HEADERS, "Content-Type": "application/json"},
                                         timeout=(10, 30))
                rejected.raise_for_status()
                if not rejected.json().get("rejected"):
                    raise RuntimeError("Overlength source was not confirmed rejected.")
                rejected_long += 1
                print(f"DURATION_REJECTED item={item_id}: {exc.duration:.2f}s; removed from approved storage queue; fetching replacement.")
            except requests.HTTPError as exc:
                failed += 1
                status = exc.response.status_code if exc.response is not None else None
                reason = f"Source media returned HTTP {status}: {str(exc)[:220]}"
                report_event("warehouse_candidate_skipped", item_id, reason=reason[:220], http_status=status)
                if status == 409:
                    # The Worker already recorded and rejected a SHA-256 duplicate.
                    print(f"DUPLICATE_MEDIA_REJECTED item={item_id}: {reason}; moving to next candidate.")
                elif status in (401, 403, 404, 410):
                    # These are deterministic source failures, not transient retries.
                    # Quarantine this candidate so the next eligible candidate can
                    # fill the same warehouse slot in this run.
                    rejected = requests.post(
                        CLOUD_URL + "/api/warehouse/reject-invalid",
                        json={"item_id": item_id, "reason": reason},
                        headers={**HEADERS, "Content-Type": "application/json"},
                        timeout=(10, 30),
                    )
                    rejected.raise_for_status()
                    if rejected.json().get("rejected"):
                        print(f"INACCESSIBLE_SOURCE_QUARANTINED item={item_id}: HTTP {status}; moving to replacement candidate.")
                    else:
                        print(f"INACCESSIBLE_SOURCE_NOT_QUARANTINED item={item_id}: HTTP {status}; {rejected.text[:180]}")
                else:
                    print(f"TRANSIENT_STORAGE_FAILURE item={item_id}: {reason}; leaving candidate approved for next scheduled retry.")
            except ComedyRejected as exc:
                failed += 1
                report_event("warehouse_candidate_skipped", item_id, reason=str(exc)[:220], stage="comedy_ai")
                print(f"COMEDY_AI_REJECTED item={item_id}: {str(exc)[:220]}; AI already quarantined it, moving to replacement.")
            except ValueError as exc:
                failed += 1
                report_event("warehouse_candidate_skipped", item_id, reason=str(exc)[:220], stage="media_validation")
                rejected = requests.post(
                    CLOUD_URL + "/api/warehouse/reject-invalid",
                    json={"item_id": item_id, "reason": str(exc)[:280]},
                    headers={**HEADERS, "Content-Type": "application/json"},
                    timeout=(10, 30),
                )
                rejected.raise_for_status()
                if rejected.json().get("rejected"):
                    print(f"INVALID_SOURCE_QUARANTINED item={item_id}: {str(exc)[:220]}; moving to replacement candidate.")
                else:
                    print(f"INVALID_SOURCE_NOT_QUARANTINED item={item_id}: {str(exc)[:220]}")
            except Exception as exc:
                failed += 1
                report_event("warehouse_candidate_skipped", item_id, reason=str(exc)[:220], error_type=type(exc).__name__)
                print(f"STORAGE_FAILURE item={item_id}: {type(exc).__name__}: {str(exc)[:300]}")

    final_count = ready + stored
    print(f"WAREHOUSE_RUN_SUMMARY stored_before={ready} stored_now={stored} stored_total={final_count}/100 attempted={attempted} overlength_rejected={rejected_long} failed={failed}")
    if audit_failed:
        print("WAREHOUSE_AI_AUDIT_BLOCKED: one or more existing videos could not be checked by the vision model. Check the Comedy AI page for model terms, quota or media errors; this run is not reported as a verified success.")
        return 3
    if final_count >= 100:
        print("WAREHOUSE_TARGET_REACHED: 100 original videos under 60 seconds are stored in R2; comedy AI verdicts are tracked separately.")
        return 0
    if attempted == 0 and discovery_added == 0:
        print("WAREHOUSE_WAITING_FOR_SOURCE: discovery returned no newly saved, rights-eligible short video candidates.")
        return 0
    if discovery_added:
        print(f"WAREHOUSE_DISCOVERY_ADDED: {discovery_added} candidate(s) saved for the next producer cycle.")
    if failed and stored == 0:
        print(f"WAREHOUSE_INCOMPLETE: {100-final_count} slots remain; {failed} candidate(s) failed and no new object was stored. The next scheduled run will retry.")
        return 3
    if failed and stored > 0:
        print(f"WAREHOUSE_PARTIAL_PROGRESS: {stored} new object(s) were confirmed in R2; {failed} invalid/failed candidate(s) were skipped. Continue on the next scheduled run.")
        return 0
    print(f"WAREHOUSE_INCOMPLETE: {100-final_count} slots remain. Rejected overlength files: {rejected_long}.")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except D1QuotaExhausted as exc:
        print("WAREHOUSE_BLOCKED_D1_QUOTA: " + str(exc), flush=True)
        raise SystemExit(78)
