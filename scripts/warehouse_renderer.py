"""Prepare existing rights-cleared R2 originals for the cloud YouTube publisher."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

import requests

BASE = os.environ["REELBOT_CLOUD_URL"].rstrip("/")
TOKEN = os.environ["REELBOT_AGENT_TOKEN"]
HEADERS = {"Authorization": "Bearer " + TOKEN}
MAX_SOURCE = 90 * 1024 * 1024
MAX_OUTPUT = 180 * 1024 * 1024
BATCH_SIZE = 5


def probe(path: Path) -> tuple[float, int, int]:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration", "-show_entries", "stream=codec_type,width,height",
         "-of", "json", str(path)],
        capture_output=True, text=True, timeout=45,
    )
    if result.returncode:
        raise ValueError("ffprobe could not inspect the video: " + result.stderr[-500:])
    data = json.loads(result.stdout)
    duration = float((data.get("format") or {}).get("duration") or 0)
    video = next((x for x in data.get("streams", []) if x.get("codec_type") == "video"), None)
    if not video:
        raise ValueError("Source has no video stream.")
    return duration, int(video.get("width") or 0), int(video.get("height") or 0)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_source(asset_id: int, destination: Path, expected_sha: str) -> int:
    response = requests.get(
        BASE + "/api/warehouse/source-download", params={"id": asset_id},
        headers=HEADERS, stream=True, timeout=(20, 180),
    )
    response.raise_for_status()
    total = 0
    digest = hashlib.sha256()
    try:
        with destination.open("wb") as output:
            for chunk in response.iter_content(1024 * 1024):
                if not chunk:
                    continue
                total += len(chunk)
                if total > MAX_SOURCE:
                    raise ValueError("Stored source exceeds the 90 MB warehouse limit.")
                digest.update(chunk)
                output.write(chunk)
    finally:
        response.close()
    if total < 1024 or digest.hexdigest() != str(expected_sha or ""):
        destination.unlink(missing_ok=True)
        raise ValueError("Stored source checksum or size verification failed.")
    duration, _, _ = probe(destination)
    if duration <= 0 or duration >= 60:
        raise ValueError("Measured source duration is not strictly under 60 seconds.")
    return total


def render(source: Path, output: Path) -> tuple[float, int, int]:
    # Fit the full source in a 9:16 canvas; blurred duplicate background avoids
    # cropping away source content. No watermark removal or third-party branding edits.
    filters = (
        "[0:v]split=2[bgsrc][fgsrc];"
        "[bgsrc]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,boxblur=20:10[bg];"
        "[fgsrc]scale=1080:1600:force_original_aspect_ratio=decrease[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=30,format=yuv420p[v]"
    )
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(source),
         "-filter_complex", filters, "-map", "[v]", "-map", "0:a?",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
         "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
         "-t", "59.9", str(output)],
        capture_output=True, text=True, timeout=600,
    )
    if result.returncode or not output.exists() or output.stat().st_size < 1024:
        raise ValueError("FFmpeg rendering failed: " + (result.stderr or "no output")[-900:])
    if output.stat().st_size > MAX_OUTPUT:
        raise ValueError("Rendered video exceeds the 180 MB publishing limit.")
    duration, width, height = probe(output)
    if duration <= 0 or duration >= 60 or width != 1080 or height != 1920:
        raise ValueError("Rendered output failed duration or 1080x1920 verification.")
    return duration, width, height


def prepare(asset: dict) -> None:
    asset_id = int(asset["id"])
    with tempfile.TemporaryDirectory(prefix="reelbot-render-") as temp:
        source = Path(temp) / "source"
        output = Path(temp) / "prepared.mp4"
        size = download_source(asset_id, source, str(asset.get("sha256") or ""))
        duration, width, height = render(source, output)
        digest = sha256_file(output)
        headers = {
            **HEADERS,
            "Content-Type": "video/mp4",
            "Content-Length": str(output.stat().st_size),
            "X-Warehouse-Asset-ID": str(asset_id),
            "X-Content-SHA256": digest,
            "X-Duration-Seconds": str(duration),
            "X-Video-Width": str(width),
            "X-Video-Height": str(height),
        }
        with output.open("rb") as stream:
            response = requests.post(
                BASE + "/api/warehouse/prepare", headers=headers, data=stream,
                timeout=(30, 240),
            )
        response.raise_for_status()
        result = response.json()
        if not result.get("prepared") or result.get("status") != "ready":
            raise RuntimeError("Worker did not confirm prepared status: " + str(result)[:300])
        print(
            f"PREPARED asset_id={asset_id} source_bytes={size} "
            f"rendered_bytes={output.stat().st_size} duration={duration:.3f} "
            f"dimensions={width}x{height} sha256={digest}"
        )


def main() -> int:
    response = requests.get(BASE + "/api/warehouse/list", headers=HEADERS, timeout=(15, 45))
    if not response.ok:
        raise RuntimeError(f"Warehouse list API HTTP {response.status_code}: {response.text[:700]}")
    payload = response.json()
    assets = [x for x in payload.get("items", []) if x.get("status") == "stored_only"]
    print("Warehouse counts:", json.dumps(payload.get("counts", {}), sort_keys=True))
    if not assets:
        print("No stored_only originals are waiting for rendering.")
        return 0
    completed = 0
    rights_blocked = 0
    operational_failures = 0
    comedy_verification_waiting = 0
    for asset in assets[:BATCH_SIZE]:
        try:
            prepare(asset)
            completed += 1
        except requests.HTTPError as exc:
            detail = exc.response.text[:400] if exc.response is not None else str(exc)
            try:
                error_payload = exc.response.json() if exc.response is not None else {}
            except ValueError:
                error_payload = {}
            if (
                error_payload.get("error") == "Source does not meet the existing publishing rights checks."
                and error_payload.get("rights_status") == "eligible_for_human_review"
            ):
                rights_blocked += 1
                print(f"ASSET_HELD_FOR_HUMAN_RIGHTS_REVIEW id={asset.get('id')} detail={detail}")
            elif error_payload.get("error") == "Comedy AI verification is required before preparing this asset for publishing.":
                comedy_verification_waiting += 1
                print(f"ASSET_WAITING_FOR_COMEDY_AI id={asset.get('id')}: visual verification has not passed yet; keeping the original safely stored.")
            else:
                operational_failures += 1
                print(f"ASSET_SKIPPED id={asset.get('id')} HTTP_ERROR={detail}")
        except Exception as exc:
            operational_failures += 1
            print(f"ASSET_SKIPPED id={asset.get('id')} ERROR={str(exc)[:500]}")
    print(
        f"Rendering batch complete: {completed}/{min(len(assets), BATCH_SIZE)} prepared; "
        f"rights_held={rights_blocked}; comedy_ai_waiting={comedy_verification_waiting}; "
        f"operational_failures={operational_failures}."
    )
    # Rights and Comedy AI holds are expected policy states, not renderer defects.
    # Keep the workflow green only when every unprepared asset is explicitly held
    # for a required human/AI gate; unexpected failures remain visible as failures.
    if operational_failures:
        return 1
    if completed == 0 and rights_blocked == 0 and comedy_verification_waiting == 0:
        return 1
    if comedy_verification_waiting:
        print("RENDERER_WAITING_FOR_COMEDY_AI: originals remain stored; the scheduled audit will retry verification.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
