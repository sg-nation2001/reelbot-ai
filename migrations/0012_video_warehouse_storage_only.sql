-- Expand warehouse state constraint to support the original-file storage-only phase.
-- SQLite cannot alter a CHECK constraint in place, so rebuild the table safely.
PRAGMA foreign_keys = OFF;

CREATE TABLE video_assets_new (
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
    CHECK (status IN ('stored_only','ready','publishing','uploaded','failed')),
  youtube_video_id TEXT UNIQUE,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  published_at INTEGER,
  last_error TEXT NOT NULL DEFAULT '',
  FOREIGN KEY (review_item_id) REFERENCES review_items(id)
);

INSERT INTO video_assets_new (
  id, review_item_id, object_key, title, category, mime_type, file_size,
  sha256, duration_seconds, width, height, status, youtube_video_id,
  created_at, updated_at, published_at, last_error
)
SELECT
  id, review_item_id, object_key, title, category, mime_type, file_size,
  sha256, duration_seconds, width, height, status, youtube_video_id,
  created_at, updated_at, published_at, last_error
FROM video_assets;

DROP INDEX IF EXISTS idx_video_assets_status_created;
DROP INDEX IF EXISTS idx_video_assets_published;
DROP TABLE video_assets;
ALTER TABLE video_assets_new RENAME TO video_assets;

CREATE INDEX IF NOT EXISTS idx_video_assets_status_created
  ON video_assets(status, created_at);
CREATE INDEX IF NOT EXISTS idx_video_assets_published
  ON video_assets(published_at DESC);

PRAGMA foreign_keys = ON;
