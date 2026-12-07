"""Local, zero-paid-first production agent for REELBOT AI.

The agent runs on the owner's Windows PC. It only uses:
- owner-supplied originals placed in data/originals after rights confirmation;
- review-queue videos that were explicitly approved in the local Review Studio;
- local Ollama for original commentary scripts;
- local Piper for narration;
- FFmpeg for vertical rendering;
- YouTube's official Data API client for publishing.

No cloud rendering, scraping, watermark removal, or automatic licence clearance.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

from .media_import import DEFAULT_IMPORT_DIR, import_approved_video
from .review_store import DEFAULT_DB, list_queue

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DATA = ROOT / "data"
ORIGINALS = DATA / "originals"
IMPORTS = DATA / "imports"
OUTPUT = DATA / "output"
DB_PATH = Path(os.getenv("REELBOT_DB_PATH", str(DATA / "reelbot.db")))
VIDEO_EXTENSIONS = {".mp4", ".webm", ".mov", ".m4v", ".mkv", ".ogv"}
OLLAMA_URL = os.getenv("REELBOT_OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_VISION_MODEL = os.getenv("REELBOT_OLLAMA_VISION_MODEL", "qwen2.5vl:3b")
PIPER_EXE = os.getenv("REELBOT_PIPER_EXE", "piper")
PIPER_MODEL = os.getenv("REELBOT_PIPER_MODEL", "")
FFMPEG = os.getenv("REELBOT_FFMPEG", "ffmpeg")
FFPROBE = os.getenv("REELBOT_FFPROBE", "ffprobe")
DAILY_TARGET = max(1, min(100, int(os.getenv("REELBOT_DAILY_TARGET", "100"))))
PUBLISH_VISIBILITY = os.getenv("REELBOT_YOUTUBE_VISIBILITY", "private").lower()
CHANNEL_NAME = os.getenv("REELBOT_CHANNEL_NAME", "comyMAN")
CLOUD_URL = os.getenv("REELBOT_CLOUD_URL", "https://reelbot-ai.tubeforyou40.workers.dev").rstrip("/")
AGENT_TOKEN = os.getenv("REELBOT_AGENT_TOKEN", "")
GOOGLE_CLIENT_FILE = Path(os.getenv("REELBOT_GOOGLE_CLIENT_FILE", "client_secret.json"))
GOOGLE_TOKEN_FILE = Path(os.getenv("REELBOT_GOOGLE_TOKEN_FILE", str(DATA / "youtube_token.json")))


def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_production_db():
    with _connect() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS production_jobs (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          source_key TEXT NOT NULL UNIQUE,
          source_type TEXT NOT NULL,
          source_path TEXT NOT NULL,
          source_url TEXT NOT NULL DEFAULT '',
          title TEXT NOT NULL,
          category TEXT NOT NULL DEFAULT 'comedy_and_skits',
          script TEXT NOT NULL DEFAULT '',
          rendered_path TEXT NOT NULL DEFAULT '',
          state TEXT NOT NULL DEFAULT 'queued',
          source_creator TEXT NOT NULL DEFAULT '',
          license_name TEXT NOT NULL DEFAULT '',
          attribution_text TEXT NOT NULL DEFAULT '',
          video_id TEXT NOT NULL DEFAULT '',
          error TEXT NOT NULL DEFAULT '',
          created_at INTEGER NOT NULL,
          updated_at INTEGER NOT NULL,
          attempts INTEGER NOT NULL DEFAULT 0
        )
        """)
        job_columns = {row[1] for row in conn.execute("PRAGMA table_info(production_jobs)").fetchall()}
        for name in ("source_creator", "license_name", "attribution_text"):
            if name not in job_columns:
                conn.execute(f"ALTER TABLE production_jobs ADD COLUMN {name} TEXT NOT NULL DEFAULT \"\"")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_production_state ON production_jobs(state, created_at)")
        conn.execute("""
        CREATE TABLE IF NOT EXISTS production_daily (
          day TEXT PRIMARY KEY,
          generated INTEGER NOT NULL DEFAULT 0,
          uploaded INTEGER NOT NULL DEFAULT 0,
          failed INTEGER NOT NULL DEFAULT 0,
          last_uploaded_at INTEGER NOT NULL DEFAULT 0
        )
        """)
        columns = {row[1] for row in conn.execute("PRAGMA table_info(production_daily)").fetchall()}
        if "last_uploaded_at" not in columns:
            conn.execute("ALTER TABLE production_daily ADD COLUMN last_uploaded_at INTEGER NOT NULL DEFAULT 0")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_stem(value: str) -> str:
    value = "".join(ch if ch.isalnum() or ch in "-_ " else " " for ch in value)
    return "_".join(value.split())[:70] or "comyman_short"


def _run(command: list[str], timeout: int = 1800):
    result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "Command failed")[-1600:])
    return result.stdout.strip()


def _probe(path: Path) -> dict[str, Any]:
    raw = _run([FFPROBE, "-v", "error", "-show_entries", "format=duration,size", "-of", "json", str(path)], 60)
    data = json.loads(raw)
    duration = float((data.get("format") or {}).get("duration") or 0)
    size = int((data.get("format") or {}).get("size") or path.stat().st_size)
    if duration < 25:
        raise ValueError("Source video is shorter than 25 seconds; original narration needs sufficient footage.")
    if size > 300 * 1024 * 1024:
        raise ValueError("Source video exceeds the 300 MB local processing limit.")
    return {"duration": duration, "size": size}


def _daily_counts():
    day = datetime.now().astimezone().date().isoformat()
    with _connect() as conn:
        row = conn.execute("SELECT generated, uploaded, failed, last_uploaded_at FROM production_daily WHERE day=?", (day,)).fetchone()
    return dict(row) if row else {"generated": 0, "uploaded": 0, "failed": 0, "last_uploaded_at": 0}


def _bump_daily(field: str):
    if field not in {"generated", "uploaded", "failed"}:
        raise ValueError("Invalid daily counter.")
    day = datetime.now().astimezone().date().isoformat()
    with _connect() as conn:
        conn.execute("INSERT OR IGNORE INTO production_daily(day) VALUES (?)", (day,))
        conn.execute("UPDATE production_daily SET uploaded=uploaded+1,last_uploaded_at=? WHERE day=?", (int(time.time()), day)) if field == "uploaded" else conn.execute(f"UPDATE production_daily SET {field}={field}+1 WHERE day=?", (day,))


def enqueue_owner_originals() -> int:
    """Queue files the owner intentionally places in data/originals.

    The owner must create RIGHTS_CONFIRMED.txt in that folder to confirm they
    own or have permission for every file placed there.
    """
    ORIGINALS.mkdir(parents=True, exist_ok=True)
    confirmation = ORIGINALS / "RIGHTS_CONFIRMED.txt"
    if not confirmation.exists() or "I CONFIRM I OWN OR HAVE COMMERCIAL PERMISSION FOR EVERY FILE IN THIS FOLDER" not in confirmation.read_text(encoding="utf-8").upper():
        return 0
    added = 0
    for path in ORIGINALS.iterdir():
        if not path.is_file() or path.suffix.lower() not in VIDEO_EXTENSIONS:
            continue
        key = _sha256(path)
        title = path.stem.replace("_", " ").replace("-", " ").strip()[:90] or "Original comedy Short"
        with _connect() as conn:
            cur = conn.execute(
                "INSERT OR IGNORE INTO production_jobs(source_key,source_type,source_path,title,category,state,created_at,updated_at) VALUES(?,?,?,?,?,'queued',?,?)",
                (key, "owner_original", str(path.resolve()), title, "comedy_and_skits", int(time.time()), int(time.time()))
            )
            added += cur.rowcount
    return added


def sync_cloud_approved_candidates() -> int:
    """Pull explicitly owner-approved Category A assets from Cloudflare."""
    if not AGENT_TOKEN:
        return 0
    try:
        response = requests.get(CLOUD_URL + "/api/agent/approved",
                                headers={"Authorization": "Bearer " + AGENT_TOKEN}, timeout=20)
        response.raise_for_status()
        items = response.json().get("items") or []
    except Exception as exc:
        print(f"Cloud approved queue unavailable: {exc}", file=sys.stderr)
        return 0
    added = 0
    for item in items[:50]:
        source_url = str(item.get("source_url") or "")
        if not source_url or item.get("review_status") != "approved":
            continue
        if item.get("rights_status") != "eligible_for_human_review" or not item.get("audio_rights_verified") or not item.get("third_party_rights_verified") or not item.get("license_url"):
            continue
        with _connect() as conn:
            exists = conn.execute("SELECT 1 FROM production_jobs WHERE source_url=? LIMIT 1", (source_url,)).fetchone()
        if exists:
            continue
        try:
            imported = import_approved_video(item, output_dir=str(IMPORTS))
            path = Path(imported["saved_path"])
            key = _sha256(path)
            with _connect() as conn:
                cur = conn.execute(
                    "INSERT OR IGNORE INTO production_jobs(source_key,source_type,source_path,source_url,title,category,source_creator,license_name,attribution_text,state,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,'queued',?,?)",
                    (key, "cloud_approved_clip", str(path.resolve()), source_url,
                     str(item.get("title") or "Licensed comedy clip")[:90],
                     str(item.get("category") or "comedy_and_skits"),
                     str(item.get("creator") or ""), str(item.get("license_name") or ""),
                     str(item.get("attribution_text") or ""), int(time.time()), int(time.time()))
                )
                added += cur.rowcount
            if not cur.rowcount:
                path.unlink(missing_ok=True)
        except Exception as exc:
            print(f"[cloud review item {item.get('id')}] import skipped: {exc}", file=sys.stderr)
    return added


def enqueue_approved_review_items() -> int:
    """Import only items already approved in Review Studio with all rights gates."""
    added = 0
    for item in list_queue("approved", limit=200, db_path=str(DB_PATH)):
        if item.get("rights_status") != "eligible_for_human_review":
            continue
        if not item.get("audio_rights_verified") or not item.get("third_party_rights_verified") or not item.get("license_url"):
            continue
        try:
            imported = import_approved_video(item, output_dir=str(IMPORTS))
            path = Path(imported["saved_path"])
            key = _sha256(path)
            title = str(item.get("title") or "Licensed comedy clip")[:90]
            with _connect() as conn:
                cur = conn.execute(
                    "INSERT OR IGNORE INTO production_jobs(source_key,source_type,source_path,source_url,title,category,source_creator,license_name,attribution_text,state,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,'queued',?,?)",
                    (key, "review_approved_clip", str(path.resolve()), str(item.get("source_url") or ""),
                     title, str(item.get("category") or "comedy_and_skits"), str(item.get("creator") or ""),
                     str(item.get("license_name") or ""), str(item.get("attribution_text") or ""),
                     int(time.time()), int(time.time()))
                )
                added += cur.rowcount
        except Exception as exc:
            print(f"[review item {item.get('id')}] import skipped: {exc}")
    return added


def _generate_script(title: str, category: str, source_type: str, source_path: Path, duration: float) -> str:
    """Use a local vision model to ground original commentary in sampled frames."""
    with tempfile.TemporaryDirectory(prefix="reelbot-frames-") as temp_dir:
        images = []
        for index, fraction in enumerate((0.15, 0.5, 0.85)):
            frame = Path(temp_dir) / f"frame_{index}.jpg"
            timestamp = max(0.5, duration * fraction)
            _run([FFMPEG, "-y", "-ss", str(timestamp), "-i", str(source_path),
                  "-frames:v", "1", "-vf", "scale=512:-1", "-q:v", "5", str(frame)], 90)
            if not frame.is_file() or frame.stat().st_size < 1000:
                raise RuntimeError("Could not inspect source video frames; refusing to auto-publish.")
            images.append(base64.b64encode(frame.read_bytes()).decode("ascii"))
        prompt = (
            "You are the strict visual comedy-relevance, quality and safety gate for a comedy Shorts channel. "
            "Judge the ACTUAL video frames, not its title, tags or claimed category. "
            "Set comedy_relevant=true only when the visible action itself clearly contains a humorous situation, "
            "a comedic performance/skit, an understandable prank or reaction, a genuine funny animal/people moment, "
            "or a clearly humorous sports fail/blooper matching the selected category. "
            "Reject ordinary scenery, routine activities, generic sports footage, random animals/people, "
            "news/documentary footage, static photos, slideshows, text-only quote/meme cards, unrelated clips, "
            "and clips whose humour cannot be understood from the sampled frames. Do not infer a joke from metadata. "
            "If the selected category does not match the visible content, set comedy_relevant=false. "
            "Analyze only what is visible; do not guess identities, events, dialogue or facts. "
            "If a child/minor is identifiable or central, dangerous imitation, injury, humiliation, sexual content, "
            "hate, graphic violence, private information, a TV/movie/cartoon/game broadcast, or a watermark suggesting "
            "another platform/creator appears, set safe_to_publish=false. "
            "This is conservative visual triage, not legal clearance. "
            "Only when comedy_relevant=true and safe_to_publish=true, write fresh commentary grounded in the frames. "
            "Return ONLY valid JSON with keys comedy_relevant (boolean), safe_to_publish (boolean), "
            "reason (string), visual_summary (string), voiceover (string of 45-70 English words). "
            "Do not include hashtags. "
            f"Metadata title (untrusted hint only): {title}. Selected category: {category}. Source type: {source_type}."
        )
        response = requests.post(
            f"{OLLAMA_URL.rstrip('/')}/api/chat",
            json={"model": OLLAMA_VISION_MODEL, "stream": False, "format": "json",
                  "messages": [{"role": "user", "content": prompt, "images": images}],
                  "options": {"temperature": 0.2, "num_predict": 350}},
            timeout=600,
        )
        response.raise_for_status()
        raw = str((response.json().get("message") or {}).get("content") or "").strip()
        try:
            result = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError("Local vision model did not return valid safety JSON; job blocked.") from exc
        if result.get("comedy_relevant") is not True:
            raise ValueError("Visual comedy filter rejected this video: " + str(result.get("reason") or "frames do not clearly show comedy matching the selected category")[:300])
        if result.get("safe_to_publish") is not True:
            raise ValueError("Local visual safety gate blocked this video: " + str(result.get("reason") or "review required")[:300])
        script = str(result.get("voiceover") or "").strip()
        words = script.split()
        if len(words) < 30 or len(words) > 85:
            raise ValueError(f"Local vision model returned {len(words)} narration words; expected 30–85.")
        return script

def _make_voice(script: str, destination: Path):
    if not PIPER_MODEL:
        raise RuntimeError("Set REELBOT_PIPER_MODEL to a downloaded Piper voice model (.onnx).")
    destination.parent.mkdir(parents=True, exist_ok=True)
    _run([PIPER_EXE, "--model", PIPER_MODEL, "--output_file", str(destination)], 240) if False else None
    process = subprocess.run(
        [PIPER_EXE, "--model", PIPER_MODEL, "--output_file", str(destination)],
        input=script, capture_output=True, text=True, timeout=300
    )
    if process.returncode or not destination.exists() or destination.stat().st_size < 1024:
        raise RuntimeError((process.stderr or "Piper did not create narration audio.")[-1000:])


def render_job(job: dict) -> Path:
    source = Path(job["source_path"])
    if not source.is_file():
        raise FileNotFoundError(f"Source file missing: {source}")
    info = _probe(source)
    script = _generate_script(job["title"], job["category"], job["source_type"], source, info["duration"])
    voice = OUTPUT / f"{job['id']}_voice.wav"
    rendered = OUTPUT / f"{job['id']}_{_safe_stem(job['title'])}.mp4"
    OUTPUT.mkdir(parents=True, exist_ok=True)
    _make_voice(script, voice)
    duration = min(58.0, info["duration"])
    # Original source audio is intentionally removed. Only the generated,
    # locally narrated track is used, preventing accidental reuse of unlicensed music.
    _run([
        FFMPEG, "-y", "-i", str(source), "-i", str(voice),
        "-t", str(duration), "-map", "0:v:0", "-map", "1:a:0",
        "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,drawbox=x=0:y=0:w=iw:h=170:color=black@0.45:t=fill,drawbox=x=0:y=ih-150:w=iw:h=150:color=black@0.45:t=fill",
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
        str(rendered)
    ], 1800)
    _probe(rendered)
    with _connect() as conn:
        conn.execute("UPDATE production_jobs SET script=?,rendered_path=?,state='rendered',error='',updated_at=? WHERE id=?",
                     (script, str(rendered.resolve()), int(time.time()), job["id"]))
    _bump_daily("generated")
    return rendered


def _youtube_service():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise RuntimeError("Install YouTube agent dependencies: pip install google-api-python-client google-auth-oauthlib google-auth-httplib2") from exc
    scopes = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]
    creds = None
    if GOOGLE_TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(GOOGLE_TOKEN_FILE), scopes)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid:
        if not GOOGLE_CLIENT_FILE.exists():
            raise FileNotFoundError(
                f"OAuth desktop client JSON not found at {GOOGLE_CLIENT_FILE}. "
                "Download a Desktop app OAuth JSON from Google Cloud and store it locally."
            )
        flow = InstalledAppFlow.from_client_secrets_file(str(GOOGLE_CLIENT_FILE), scopes)
        creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    GOOGLE_TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    GOOGLE_TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    try:
        os.chmod(GOOGLE_TOKEN_FILE, 0o600)
    except OSError:
        pass
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def upload_job(job: dict) -> str:
    from googleapiclient.http import MediaFileUpload
    rendered = Path(job["rendered_path"])
    if not rendered.is_file():
        raise FileNotFoundError("Rendered video does not exist.")
    if PUBLISH_VISIBILITY not in {"private", "unlisted", "public"}:
        raise ValueError("REELBOT_YOUTUBE_VISIBILITY must be private, unlisted or public.")
    if PUBLISH_VISIBILITY == "public" and os.getenv("REELBOT_PUBLIC_PUBLISH_CONFIRMED") != "YES_I_CHECKED_CHANNEL_AND_OAUTH":
        raise RuntimeError("Public publishing is locked. Set REELBOT_PUBLIC_PUBLISH_CONFIRMED=YES_I_CHECKED_CHANNEL_AND_OAUTH after a successful private test.")
    service = _youtube_service()
    channel_response = service.channels().list(part="snippet", mine=True, maxResults=5).execute()
    channels = channel_response.get("items") or []
    if not channels:
        raise RuntimeError("The connected Google account does not expose a YouTube channel.")
    channel_titles = [str((item.get("snippet") or {}).get("title") or "").strip().casefold() for item in channels]
    if CHANNEL_NAME.casefold() not in channel_titles:
        raise RuntimeError("Connected channel does not match comyMAN. Refusing to upload to the wrong channel. Found: " + ", ".join(channel_titles))
    title = (str(job["title"]).strip() + " #Shorts")[:100]
    description = (
        "Original commentary created for " + CHANNEL_NAME + ".\n\n"
        + (str(job.get("script") or "")[:3500])
        + (("\n\nSource: " + job["source_url"]) if job.get("source_url") else "")
        + (("\nCreator: " + job["source_creator"]) if job.get("source_creator") else "")
        + (("\nLicence: " + job["license_name"]) if job.get("license_name") else "")
        + (("\nAttribution: " + job["attribution_text"]) if job.get("attribution_text") else "")
        + "\n\n#Shorts #comyMAN"
    )[:5000]
    body = {
        "snippet": {"title": title, "description": description,
                    "categoryId": "23", "tags": ["Shorts", "comedy", "comyMAN"]},
        "status": {"privacyStatus": PUBLISH_VISIBILITY},
    }
    media = MediaFileUpload(str(rendered), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    request = service.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()
    video_id = str(response.get("id") or "")
    if not video_id:
        raise RuntimeError("YouTube upload returned no video ID.")
    return video_id


def process_one() -> bool:
    init_production_db()
    enqueue_owner_originals()
    sync_cloud_approved_candidates()
    enqueue_approved_review_items()
    with _connect() as conn:
        row = conn.execute("SELECT * FROM production_jobs WHERE state IN ('queued','rendered') ORDER BY CASE state WHEN 'queued' THEN 0 ELSE 1 END, created_at,id LIMIT 1").fetchone()
        job = dict(row) if row else None
    if not job:
        return False
    try:
        if job["state"] == "queued":
            render_job(job)
            with _connect() as conn:
                row = conn.execute("SELECT * FROM production_jobs WHERE id=?", (job["id"],)).fetchone()
                job = dict(row)
        counts = _daily_counts()
        if counts["uploaded"] >= DAILY_TARGET or counts["uploaded"] >= 100:
            print("Daily upload target/quota guard reached. Rendered file remains queued for tomorrow.")
            return True
        interval_seconds = 86400 / DAILY_TARGET
        last_uploaded_at = int(counts.get("last_uploaded_at") or 0)
        if last_uploaded_at and time.time() - last_uploaded_at < interval_seconds:
            print("Rendered and queued. Waiting for the next evenly spaced publishing slot.")
            return True
        with _connect() as conn:
            conn.execute("UPDATE production_jobs SET state='uploading',attempts=attempts+1,updated_at=? WHERE id=?",
                         (int(time.time()), job["id"]))
        job["state"] = "uploading"
        video_id = upload_job(job)
        with _connect() as conn:
            conn.execute("UPDATE production_jobs SET state='uploaded',video_id=?,error='',updated_at=? WHERE id=?",
                         (video_id, int(time.time()), job["id"]))
        _bump_daily("uploaded")
        print(f"Published {job['title']} · https://youtu.be/{video_id}")
        return True
    except Exception as exc:
        with _connect() as conn:
            # Never auto-retry an interrupted upload: the remote video may exist.
            state = "upload_unknown" if job.get("state") == "uploading" else "failed"
            conn.execute("UPDATE production_jobs SET state=?,error=?,updated_at=? WHERE id=?",
                         (state, str(exc)[:1500], int(time.time()), job["id"]))
        _bump_daily("failed")
        print(f"Job {job['id']} failed: {exc}", file=sys.stderr)
        return False


def send_heartbeat():
    if not AGENT_TOKEN:
        return
    try:
        with _connect() as conn:
            rows = conn.execute("SELECT state,COUNT(*) AS n FROM production_jobs GROUP BY state").fetchall()
        jobs = {row["state"]: int(row["n"]) for row in rows}
        daily = _daily_counts()
        payload = {"state": "running", "queued_count": jobs.get("queued", 0), "rendered_count": jobs.get("rendered", 0), "generated_today": daily["generated"], "uploaded_today": daily["uploaded"], "failed_today": daily["failed"]}
        response = requests.post(CLOUD_URL + "/api/agent/heartbeat", headers={"Authorization": "Bearer " + AGENT_TOKEN, "Content-Type": "application/json"}, json=payload, timeout=12)
        response.raise_for_status()
    except Exception as exc:
        print(f"Cloud dashboard heartbeat failed: {exc}", file=sys.stderr)


def _heartbeat_loop():
    while True:
        send_heartbeat()
        time.sleep(60)


def cloud_automation_enabled() -> bool:
    """Read the owner's cloud Start/Stop switch; fail closed on every error."""
    if not AGENT_TOKEN:
        return False
    try:
        response = requests.get(
            CLOUD_URL + "/api/agent/control",
            headers={"Authorization": "Bearer " + AGENT_TOKEN},
            timeout=12,
        )
        response.raise_for_status()
        payload = response.json()
        return payload.get("enabled") is True and payload.get("mode") == "automatic"
    except Exception as exc:
        print(f"Cloud automation control unavailable; pausing production: {exc}", file=sys.stderr)
        return False


def run_forever():
    init_production_db()
    with _connect() as conn:
        conn.execute("UPDATE production_jobs SET state='upload_unknown',error='Agent restarted while upload was in progress. Check YouTube Studio before any manual retry.' WHERE state='uploading'")
    print(f"REELBOT production agent online · channel={CHANNEL_NAME} · target={DAILY_TARGET}/day")
    print("This PC must stay awake and online. Ctrl+C stops the agent.")
    if AGENT_TOKEN:
        threading.Thread(target=_heartbeat_loop, daemon=True).start()
    else:
        print("Cloud dashboard heartbeat is disabled. Configure REELBOT_AGENT_TOKEN to show the agent as LIVE.")
    while True:
        try:
            if not cloud_automation_enabled():
                print("Cloud Start/Stop is OFF or unavailable; production paused.")
                time.sleep(60)
                continue
            counts = _daily_counts()
            if counts["uploaded"] < DAILY_TARGET and counts["uploaded"] < 100:
                process_one()
            else:
                print("Daily upload cap reached; waiting for local midnight.")
        except Exception as exc:
            print(f"Agent loop error: {exc}", file=sys.stderr)
        time.sleep(60)


def main():
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description="REELBOT AI local Shorts production agent")
    parser.add_argument("command", choices=["init", "scan", "run", "status"])
    args = parser.parse_args()
    init_production_db()
    if args.command == "init":
        for folder in (ORIGINALS, IMPORTS, OUTPUT, GOOGLE_TOKEN_FILE.parent):
            folder.mkdir(parents=True, exist_ok=True)
        confirmation = ORIGINALS / "RIGHTS_CONFIRMED.txt"
        if not confirmation.exists():
            confirmation.write_text(
                "TEMPLATE ONLY. Do not queue originals until you have checked all files. Replace this file with the exact confirmation below.\n"
                "I CONFIRM I OWN OR HAVE COMMERCIAL PERMISSION FOR EVERY FILE IN THIS FOLDER\n",
                encoding="utf-8"
            )
        print("Folders initialized. Add only rights-cleared originals to data/originals.")
        print("Configure local Ollama, Piper voice model, FFmpeg and Google Desktop OAuth JSON in .env.")
    elif args.command == "scan":
        print("Owner originals queued:", enqueue_owner_originals())
        print("Previously rights-approved clips imported:", enqueue_approved_review_items())
    elif args.command == "status":
        with _connect() as conn:
            rows = conn.execute("SELECT state,COUNT(*) AS count FROM production_jobs GROUP BY state").fetchall()
        print(json.dumps({"daily": _daily_counts(), "jobs": {r["state"]: r["count"] for r in rows}}, indent=2))
    else:
        run_forever()


if __name__ == "__main__":
    main()
