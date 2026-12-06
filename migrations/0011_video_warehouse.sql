-- Durable video warehouse metadata stored in the existing REELBOT D1 database.
-- Video bytes live in the private R2 bucket bound as VIDEO_BUCKET.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS video_assets (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  review_item_id INTEGER NOT NULL UNIQUE,
  object_key TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL DEFAULT '',
  category TEXT NOT NULL DEFAULT '',
  mime_type TEXT NOT NULL DEFAULT 'video/mp4',
  file_size INTEGER NOT NULL DEFAULT 0,
  sha256 TEXT NOT NULL DEFAULT '',
  duration_seconds REAL NOT NULL DEFAULT 0,
  width INTEGER NOT NULL DEFAULT 0,
  height INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'ready'
    CHECK (status IN ('ready','publishing','uploaded','failed')),
  youtube_video_id TEXT UNIQUE,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  published_at INTEGER,
  last_error TEXT NOT NULL DEFAULT '',
  FOREIGN KEY (review_item_id) REFERENCES review_items(id)
);

CREATE INDEX IF NOT EXISTS idx_video_assets_status_created
  ON video_assets(status, created_at);
CREATE INDEX IF NOT EXISTS idx_video_assets_published
  ON video_assets(published_at DESC);

CREATE TABLE IF NOT EXISTS video_production_jobs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  review_item_id INTEGER NOT NULL UNIQUE,
  status TEXT NOT NULL DEFAULT 'queued'
    CHECK (status IN ('queued','rendering','stored','failed')),
  attempts INTEGER NOT NULL DEFAULT 0,
  claimed_at INTEGER,
  completed_at INTEGER,
  last_error TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  FOREIGN KEY (review_item_id) REFERENCES review_items(id)
);
CREATE INDEX IF NOT EXISTS idx_video_production_jobs_status
  ON video_production_jobs(status, created_at);
