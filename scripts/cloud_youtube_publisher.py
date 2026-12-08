"""Batch cloud publisher run by GitHub-hosted Actions (no owner PC required)."""
from __future__ import annotations
import os, sys, time, tempfile, json
from pathlib import Path
from urllib.parse import urlparse, urljoin

import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

CLOUD_URL = os.environ["REELBOT_CLOUD_URL"].rstrip("/")
TOKEN = os.environ["REELBOT_AGENT_TOKEN"]
CLIENT_ID = os.environ["YOUTUBE_CLIENT_ID"]
CLIENT_SECRET = os.environ["YOUTUBE_CLIENT_SECRET"]
MAX_BYTES = 500 * 1024 * 1024
ALLOWED = {"upload.wikimedia.org", "archive.org", "www.archive.org", "pixabay.com", "cdn.pixabay.com"}

def api(path, payload=None):
    """Call the queue API with bounded retries for transient network/provider errors."""
    last_error = None
    for attempt in range(4):
        try:
            response = requests.post(
                CLOUD_URL + path, json=payload or {},
                headers={"Authorization": "Bearer " + TOKEN},
                timeout=(10, 45),
            )
            if response.status_code not in (408, 425, 429) and response.status_code < 500:
                response.raise_for_status()
                return response.json()
            response_text = response.text[:1200]
            # Cloudflare D1 free-tier exhaustion is a hard daily quota, not a
            # transient 5xx. Retrying the same Worker endpoint only burns time
            # and creates more load; stop this run with a precise operator message.
            if "exceeded D1's free tier daily row read limit" in response_text or "D1_ERROR" in response_text and "daily row read limit" in response_text:
                raise RuntimeError(
                    "D1_DAILY_READ_LIMIT: Cloudflare D1 has exhausted its daily row-read allowance. "
                    "No publishing state was changed by this retry loop. Wait for the UTC reset or upgrade D1, then rerun."
                )
            last_error = RuntimeError(
                "Queue API returned HTTP " + str(response.status_code) + ": " + response_text[:500]
            )
            retry_after = response.headers.get("Retry-After", "")
            try:
                delay = min(20.0, max(1.0, float(retry_after)))
            except (TypeError, ValueError):
                delay = min(8.0, 0.8 * (2 ** attempt))
        except (requests.Timeout, requests.ConnectionError) as exc:
            last_error = exc
            delay = min(8.0, 0.8 * (2 ** attempt))
        if attempt < 3:
            print(f"Queue API transient failure; retry {attempt + 1}/3 in {delay:.1f}s: {last_error}", file=sys.stderr)
            time.sleep(delay)
    raise RuntimeError("Queue API failed after bounded retries: " + str(last_error)[:300])

def get_channel_refresh_token(channel_slot: int) -> str:
    result = api("/api/agent/youtube-token", {"channel_slot": int(channel_slot)})
    token = str(result.get("refresh_token") or "")
    if not token:
        raise RuntimeError(f"Channel slot {channel_slot} returned no refresh token.")
    return token


def download_warehouse_asset(asset_id: int, destination: Path, expected_sha256: str):
    """Retrieve an already-rendered private R2 object and verify its checksum."""
    digest = __import__("hashlib").sha256()
    total = 0
    response = requests.get(
        CLOUD_URL + "/api/warehouse/download",
        params={"id": int(asset_id)},
        headers={"Authorization": "Bearer " + TOKEN},
        stream=True, timeout=(20, 180),
    )
    response.raise_for_status()
    try:
        with destination.open("wb") as output:
            for chunk in response.iter_content(1024 * 1024):
                if not chunk:
                    continue
                total += len(chunk)
                if total > 90 * 1024 * 1024:
                    raise ValueError("Warehouse object exceeds the configured 90 MB limit.")
                digest.update(chunk)
                output.write(chunk)
    finally:
        response.close()
    actual = digest.hexdigest()
    if total < 1024 or actual != str(expected_sha256 or ""):
        destination.unlink(missing_ok=True)
        raise ValueError("Warehouse object checksum/size verification failed.")
    verify_short(destination)
    return total

def download(url: str, destination: Path):
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not (host in ALLOWED or host.endswith(".archive.org") or host.endswith(".pixabay.com")):
        raise ValueError("Media host is not on REELBOT's approved source allowlist.")
    total = 0
    current = url
    for redirect_count in range(6):
        parsed = urlparse(current)
        host = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or not (host in ALLOWED or host.endswith(".archive.org") or host.endswith(".pixabay.com")):
            raise ValueError("Media redirect left the approved source host allowlist.")
        # Wikimedia may reject anonymous/default Python requests. Identify the
        # application and provide the Commons page as referrer for its media CDN.
        request_headers = {
            "User-Agent": "REELBOT-AI/0.4 (licensed media publisher; https://github.com/sg-nation2001/reelbot-ai)",
            "Accept": "video/*,application/octet-stream;q=0.9,*/*;q=0.8",
        }
        if host == "upload.wikimedia.org":
            request_headers["Referer"] = "https://commons.wikimedia.org/"
        response = requests.get(
            current, headers=request_headers, stream=True,
            timeout=(20, 90), allow_redirects=False
        )
        if response.status_code in (301, 302, 303, 307, 308):
            location = response.headers.get("Location")
            response.close()
            if not location or redirect_count == 5:
                raise ValueError("Media source returned an invalid or excessive redirect.")
            current = urljoin(current, location)
            continue
        response.raise_for_status()
        length = int(response.headers.get("Content-Length") or 0)
        if length > MAX_BYTES:
            response.close()
            raise ValueError("Video exceeds the 500 MB cloud upload limit.")
        try:
            with destination.open("wb") as f:
                for chunk in response.iter_content(1024 * 1024):
                    if not chunk:
                        continue
                    total += len(chunk)
                    if total > MAX_BYTES:
                        raise ValueError("Video exceeded the 500 MB cloud upload limit.")
                    f.write(chunk)
        finally:
            response.close()
        break
    if not destination.exists():
        raise ValueError("Media source could not be downloaded.")
    if total < 1024:
        raise ValueError("Downloaded video is empty or invalid.")
    return total

def verify_short(path: Path):
    import json, subprocess
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-show_entries", "stream=codec_type,width,height",
                        "-of", "json", str(path)], capture_output=True, text=True, timeout=45)
    if p.returncode:
        raise ValueError("Could not inspect downloaded video.")
    data = json.loads(p.stdout)
    duration = float((data.get("format") or {}).get("duration") or 0)
    video = next((x for x in data.get("streams", []) if x.get("codec_type") == "video"), None)
    if not video or not video.get("width") or not video.get("height"):
        raise ValueError("Source has no readable video stream.")
    if duration <= 0 or duration >= 60:
        raise ValueError("Source rejected: REELBOT only accepts videos shorter than 60 seconds.")
    # Landscape sources continue to the cloud editor for safe 9:16 reframing.

def render_short(source: Path, output: Path):
    """Create a consistent 1080x1920 H.264 Short on the hosted runner."""
    import subprocess
    video_filter = (
        "[0:v]split=2[bgsrc][fgsrc];"
        "[bgsrc]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,boxblur=20:10[bg];"
        "[fgsrc]scale=1080:1600:force_original_aspect_ratio=decrease[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=30,"
        "format=yuv420p[v]"
    )
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(source), "-filter_complex", video_filter,
        "-map", "[v]", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-movflags", "+faststart", "-t", "180", str(output),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=600)
    if result.returncode != 0 or not output.exists() or output.stat().st_size < 1024:
        detail = (result.stderr or "FFmpeg produced no output.")[-1200:]
        raise ValueError("Automatic cloud edit failed: " + detail)
    if output.stat().st_size > 180 * 1024 * 1024:
        raise ValueError("Rendered Short exceeds the 180 MB upload safety limit.")
    verify_short(output)

def publish(item, path: Path, refresh_token: str):
    creds = Credentials(
        token=None, refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=CLIENT_ID, client_secret=CLIENT_SECRET,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    creds.refresh(Request())
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
    attribution = (item.get("attribution_text") or "").strip()
    description = " #Shorts"
    if attribution:
        description = attribution[:1800] + "\n\n#Shorts"
    title = (item.get("title") or "comyMAN Short").strip()[:95]
    body = {
        "snippet": {"title": title, "description": description,
                    "categoryId": "23", "tags": ["Shorts", "comedy"]},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
    }
    request = youtube.videos().insert(
        part="snippet,status", body=body,
        media_body=MediaFileUpload(str(path), chunksize=8 * 1024 * 1024,
                                   resumable=True, mimetype=(item.get("mime_type") if str(item.get("mime_type") or "").startswith("video/") else "video/mp4")),
        notifySubscribers=False,
    )
    response = None
    while response is None:
        status, response = request.next_chunk(num_retries=5)
        if status:
            print(f"YouTube upload: {int(status.progress() * 100)}%")

    video_id = response["id"]
    # videos.insert requested the status part, so verify YouTube's returned
    # authoritative status without requiring broader OAuth scopes.
    privacy = (response.get("status") or {}).get("privacyStatus", "")
    if privacy != "public":
        raise RuntimeError("YouTube accepted the upload but did not confirm public visibility; refusing to mark it published.")
    print(f"Verified YouTube visibility: {privacy} ({video_id})")
    return video_id, title

def main():
    # Three uploads per run pairs with the 15-minute workflow schedule and
    # allows the publisher to catch up several due slots without one run per video.
    max_uploads = 3
    uploaded = 0
    # Reconcile any prior public uploads whose R2 object cleanup was interrupted.
    try:
        cleanup = api("/api/warehouse/cleanup-uploaded", {})
        print("R2 cleanup reconciliation:", json.dumps(cleanup, sort_keys=True))
    except Exception as cleanup_exc:
        print("R2 cleanup reconciliation deferred:", str(cleanup_exc)[:300])
    # Allow failed candidates to be skipped/retried without discarding a
    # successful upload earlier in the same run. The cloud claim API caps
    # retries per job; a 3x attempt budget lets bad/oversized media be exhausted
    # while still finding the next eligible candidate.
    for _ in range(max_uploads * 3):
        if uploaded >= max_uploads:
            break
        claim = api("/api/cloud-publisher/claim")
        if not claim.get("claimed"):
            reason = claim.get("reason", "empty queue")
            if uploaded:
                print(f"Run complete: {uploaded} public upload(s); stopping: {reason}")
                return 0
            print("No due approved video is ready:", reason)
            if reason == "youtube_channel_upload_limit":
                print("YouTube channel upload limit reached. Publisher is safely paused for the cooldown; queued candidates are preserved.")
                return 0
            if reason == "no_approved_video":
                print("ERROR: Due schedule slot exists, but no publishable source is queued.", file=sys.stderr)
                return 2
            return 0

        job_id = int(claim["job_id"])
        item = claim["item"]
        channel_slot = int(claim.get("channel_slot") or 0)
        try:
            if channel_slot < 1 or channel_slot > 10:
                raise RuntimeError("Publisher claim did not include a valid connected YouTube channel slot.")
            refresh_token = get_channel_refresh_token(channel_slot)
            print(f"Publishing through connected YouTube channel slot {channel_slot}.")
            with tempfile.TemporaryDirectory(prefix="reelbot-cloud-") as td:
                rendered = Path(td) / "warehouse-short.mp4"
                asset_id = int(item.get("asset_id") or 0)
                if asset_id < 1:
                    raise RuntimeError("Publisher claim did not include a prepared warehouse asset.")
                size = download_warehouse_asset(asset_id, rendered, item.get("asset_sha256"))
                print(f"Retrieved and checksum-verified prepared R2 asset {asset_id} ({size} bytes).")
                video_id, title = publish(item, rendered, refresh_token)
            completion = api("/api/cloud-publisher/complete", {
                "job_id": job_id, "status": "uploaded", "video_id": video_id, "title": title, "privacy_status": "public",
                "category_key": item.get("category") or "uncategorized", "channel_slot": channel_slot,
            })
            print("Publisher completion:", json.dumps(completion, sort_keys=True))
            try:
                cleanup = api("/api/warehouse/cleanup-uploaded", {})
                print("R2 cleanup after upload:", json.dumps(cleanup, sort_keys=True))
            except Exception as cleanup_exc:
                print("R2 cleanup after upload deferred:", str(cleanup_exc)[:300])
            uploaded += 1
            print(f"Rendered and published publicly via channel slot {channel_slot} ({uploaded}/{max_uploads} this run): https://www.youtube.com/watch?v={video_id} ({size} bytes)")
        except Exception as exc:
            message = (str(exc) or type(exc).__name__)[:500]
            lowered = message.casefold()
            # YouTube's channel daily-upload ceiling is global, not a bad-source
            # error. Stop this entire batch immediately and preserve the item for
            # retry after the channel cooldown instead of failing every queued clip.
            channel_limit = (
                "exceeded the number of videos they may upload" in lowered
                or "uploadlimitexceeded" in lowered
                or "upload limit" in lowered and "video" in lowered
            )
            if channel_limit:
                deferred_error = "youtube_channel_upload_limit: " + message
                try:
                    result = api("/api/cloud-publisher/complete", {
                        "job_id": job_id, "status": "failed", "error": deferred_error
                    })
                    print("YouTube channel upload cap detected. Queue preserved; automatic publishing paused for 24 hours. " + str(result))
                except Exception as report_error:
                    print("Could not record YouTube upload cooldown:", report_error, file=sys.stderr)
                return 0
            try:
                api("/api/cloud-publisher/complete", {"job_id": job_id, "status": "failed", "error": message})
            except Exception as report_error:
                print("Could not report job result:", report_error, file=sys.stderr)
            print("Cloud publish failed; moving to the next eligible candidate:", message, file=sys.stderr)
            continue

    print(f"Run complete: {uploaded} public upload(s); failed candidates were skipped after retry limits.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
