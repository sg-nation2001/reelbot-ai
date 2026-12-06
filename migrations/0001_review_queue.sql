-- REELBOT AI D1 review queue. Apply only to reelbot-ai-db.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS review_items (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  category TEXT NOT NULL,
  source_url TEXT NOT NULL UNIQUE,
  media_url TEXT,
  mime_type TEXT,
  creator TEXT,
  license_name TEXT,
  license_url TEXT,
  duration_seconds REAL,
  rights_status TEXT NOT NULL DEFAULT 'rejected',
  rights_notes TEXT NOT NULL DEFAULT '',
  audio_rights_verified INTEGER NOT NULL DEFAULT 0,
  third_party_rights_verified INTEGER NOT NULL DEFAULT 0,
  attribution_text TEXT NOT NULL DEFAULT '',
  review_status TEXT NOT NULL DEFAULT 'pending'
    CHECK (review_status IN ('pending','approved','rejected')),
  reviewer TEXT,
  reviewer_notes TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  reviewed_at INTEGER
);
CREATE INDEX IF NOT EXISTS idx_review_items_status_created
  ON review_items(review_status, created_at DESC);

CREATE TABLE IF NOT EXISTS audit_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  event_type TEXT NOT NULL,
  item_id INTEGER,
  actor TEXT NOT NULL,
  details_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  FOREIGN KEY (item_id) REFERENCES review_items(id)
);
CREATE INDEX IF NOT EXISTS idx_audit_log_created ON audit_log(created_at DESC);

CREATE TABLE IF NOT EXISTS owner_sessions (
  token_hash TEXT PRIMARY KEY,
  created_at INTEGER NOT NULL,
  expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_owner_sessions_expiry ON owner_sessions(expires_at);
