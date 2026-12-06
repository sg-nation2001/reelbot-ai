"""Fill the private R2 warehouse with rendered, owner-approved Shorts."""
from __future__ import annotations
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

import requests
from cloud_youtube_publisher import CLOUD_URL, TOKEN, download, render_short, verify_short

HEADERS = {"Authorization": "Bearer " + TOKEN}

def probe(path: Path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-show_entries", "stream=codec_type,width,height", "-of", "json", str(path)],
        capture_output=True, text=True, timeout=45,
    )
    if result.returncode:
        raise ValueError("Could not inspect rendered MP4.")
    data = json.loads(result.stdout)
    duration = float((data.get("format") or {}).get("duration") or 0)
    video = next((x for x in data.get("streams", []) if x.get("codec_type") == "video"), None)
    if not video or int(video.get("width") or 0) != 1080 or int(video.get("height") or 0) != 1920:
        raise ValueError("Rendered file is not 1080x1920.")
    if duration <= 0 or duration >= 60:
        raise ValueError("Rendered file is not a valid Short under 60 seconds.")
    return duration, int(video["width"]), int(video["height"])

def main():
    response = requests.get(CLOUD_URL + "/api/warehouse/candidates", headers=HEADERS, timeout=(10, 45))
    response.raise_for_status()
    payload = response.json()
    candidates = payload.get("items") or []
    ready = int(payload.get("ready_count") or 0)
    diagnostics = payload.get("diagnostics") or {}
    print(f"Warehouse: {ready}/20 ready; {len(candidates)} candidate(s) available.")
    print("Eligibility diagnostics: " + json.dumps(diagnostics, sort_keys=True))
    stored = 0
    for item in candidates:
        if ready + stored >= 20:
            break
        item_id = int(item["id"])
        try:
            with tempfile.TemporaryDirectory(prefix="reelbot-warehouse-") as td:
                source = Path(td) / "source.mp4"
                output = Path(td) / "prepared-short.mp4"
                size = download(item["media_url"], source)
                verify_short(source)
                render_short(source, output)
                duration, width, height = probe(output)
                if output.stat().st_size > 90 * 1024 * 1024:
                    raise ValueError("Rendered file exceeds the 90 MB Worker upload limit.")
                digest = hashlib.sha256(output.read_bytes()).hexdigest()
                headers = {
                    **HEADERS,
                    "Content-Type": "video/mp4",
                    "Content-Length": str(output.stat().st_size),
                    "X-Review-Item-ID": str(item_id),
                    "X-Video-Title": str(item.get("title") or "comyMAN Short")[:200],
                    "X-Video-Category": str(item.get("category") or "uncategorized")[:80],
                    "X-Content-SHA256": digest,
                    "X-Duration-Seconds": str(duration),
                    "X-Video-Width": str(width),
                    "X-Video-Height": str(height),
                }
                with output.open("rb") as stream:
                    saved = requests.post(
                        CLOUD_URL + "/api/warehouse/store", data=stream,
                        headers=headers, timeout=(20, 300),
                    )
                saved.raise_for_status()
                result = saved.json()
                if not result.get("stored"):
                    raise RuntimeError("Worker did not confirm R2 storage.")
                print(f"Stored verified MP4 for review item {item_id}: {output.stat().st_size} bytes; sha256={digest}; source={size} bytes.")
                stored += 1
        except Exception as exc:
            print(f"Warehouse preparation failed for review item {item_id}: {str(exc)[:300]}")
    print(f"Warehouse producer finished: {stored} newly stored; target capacity 20.")
    if ready + stored < 20 and not candidates:
        print("WAREHOUSE_WAITING_FOR_ELIGIBLE_SOURCE: no source currently satisfies owner approval, licence, audio-rights, third-party-rights, media URL and under-60-second checks.")
        print("This is not a successful fill. The scheduled five-minute run will retry after discovery/review data changes.")
        return 2
    if stored == 0 and candidates:
        print("WAREHOUSE_RETRY_REQUIRED: candidates existed but none could be rendered and stored; inspect per-item errors above.")
        return 3
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
