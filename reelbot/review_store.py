"""Persistent local SQLite queue for discovered video candidates."""
from __future__ import annotations
import json
import os
import sqlite3
from pathlib import Path
from typing import Optional

DEFAULT_DB = os.getenv("REELBOT_DB_PATH", "data/reelbot.db")

def _connect(db_path: str = DEFAULT_DB):
    path = Path(db_path)
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: str = DEFAULT_DB):
    with _connect(db_path) as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS review_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT,
            source_url TEXT NOT NULL UNIQUE,
            media_url TEXT,
            creator TEXT,
            license_name TEXT,
            license_url TEXT,
            rights_status TEXT NOT NULL DEFAULT 'needs_review',
            rights_notes TEXT,
            audio_rights_verified INTEGER NOT NULL DEFAULT 0,
            third_party_rights_verified INTEGER NOT NULL DEFAULT 0,
            attribution_text TEXT,
            review_status TEXT NOT NULL DEFAULT 'pending',
            reviewer TEXT,
            reviewer_notes TEXT,
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
            reviewed_at TEXT
        )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_review_status ON review_items(review_status)")
        conn.commit()

def add_candidate(item: dict, db_path: str = DEFAULT_DB) -> dict:
    rights = item.get("rights") or {}
    source_url = (item.get("source_url") or "").strip()
    if not source_url:
        raise ValueError("A source_url is required.")
    init_db(db_path)
    with _connect(db_path) as conn:
        conn.execute("""
        INSERT OR IGNORE INTO review_items
        (title, category, source_url, media_url, creator, license_name, license_url,
         rights_status, rights_notes, audio_rights_verified, third_party_rights_verified)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0)
        """, (
            (item.get("title") or "Untitled")[:500],
            item.get("category"),
            source_url,
            item.get("media_url"),
            rights.get("creator"),
            rights.get("license_name"),
            rights.get("license_url"),
            rights.get("status") or "needs_review",
            rights.get("notes"),
        ))
        row = conn.execute("SELECT * FROM review_items WHERE source_url=?", (source_url,)).fetchone()
        return dict(row)

def add_candidates(items: list[dict], db_path: str = DEFAULT_DB) -> dict:
    added, existing, errors = 0, 0, []
    for item in items:
        before = get_by_source(item.get("source_url", ""), db_path)
        try:
            row = add_candidate(item, db_path)
            if before:
                existing += 1
            else:
                added += 1
        except ValueError as exc:
            errors.append(str(exc))
    return {"added": added, "already_present": existing, "errors": errors}

def get_by_source(source_url: str, db_path: str = DEFAULT_DB) -> Optional[dict]:
    init_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM review_items WHERE source_url=?", (source_url,)).fetchone()
        return dict(row) if row else None

def get_item(item_id: int, db_path: str = DEFAULT_DB) -> Optional[dict]:
    init_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM review_items WHERE id=?", (item_id,)).fetchone()
        return dict(row) if row else None

def list_queue(status: str = "pending", limit: int = 50, db_path: str = DEFAULT_DB) -> list[dict]:
    init_db(db_path)
    allowed = {"pending", "approved", "rejected", "all"}
    if status not in allowed:
        raise ValueError("status must be pending, approved, rejected, or all")
    limit = max(1, min(int(limit), 200))
    with _connect(db_path) as conn:
        if status == "all":
            rows = conn.execute("SELECT * FROM review_items ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM review_items WHERE review_status=? ORDER BY created_at DESC LIMIT ?", (status, limit)).fetchall()
        return [dict(row) for row in rows]

def decide_item(
    item_id: int,
    decision: str,
    reviewer: str,
    notes: str = "",
    verify_audio: bool = False,
    verify_third_party: bool = False,
    attribution_text: str = "",
    db_path: str = DEFAULT_DB,
) -> dict:
    if decision not in {"approved", "rejected"}:
        raise ValueError("decision must be approved or rejected")
    if not reviewer.strip():
        raise ValueError("reviewer is required")
    item = get_item(item_id, db_path)
    if not item:
        raise KeyError("Review item not found")
    if decision == "approved":
        if item["rights_status"] != "eligible_for_human_review":
            raise ValueError("Cannot approve: the source licence is not eligible for human review.")
        if not verify_audio or not verify_third_party:
            raise ValueError("Cannot approve: audio rights and third-party rights must both be verified.")
        if item["license_name"] and "by" in item["license_name"].lower() and not attribution_text.strip():
            raise ValueError("Attribution text is required for attribution licences.")
        if not item["license_url"]:
            raise ValueError("Cannot approve: a source licence URL is required.")
    with _connect(db_path) as conn:
        conn.execute("""
        UPDATE review_items
        SET review_status=?, reviewer=?, reviewer_notes=?, audio_rights_verified=?,
            third_party_rights_verified=?, attribution_text=?,
            reviewed_at=strftime('%Y-%m-%dT%H:%M:%fZ','now')
        WHERE id=?
        """, (decision, reviewer.strip(), notes, int(verify_audio), int(verify_third_party),
              attribution_text, item_id))
        row = conn.execute("SELECT * FROM review_items WHERE id=?", (item_id,)).fetchone()
        return dict(row)
