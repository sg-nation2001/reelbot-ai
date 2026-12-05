-- Cloud publisher queue. Claims are idempotent per review item and per schedule slot.
CREATE TABLE IF NOT EXISTS cloud_publish_jobs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  review_item_id INTEGER NOT NULL UNIQUE,
  slot_id INTEGER NOT NULL UNIQUE,
  status TEXT NOT NULL DEFAULT 'uploading'
    CHECK (status IN ('uploading','uploaded','failed')),
  video_id TEXT UNIQUE,
  error TEXT NOT NULL DEFAULT '',
  claimed_at INTEGER NOT NULL,
  completed_at INTEGER,
  FOREIGN KEY (review_item_id) REFERENCES review_items(id),
  FOREIGN KEY (slot_id) REFERENCES automation_slots(id)
);
CREATE INDEX IF NOT EXISTS idx_cloud_publish_jobs_status
  ON cloud_publish_jobs(status, claimed_at DESC);
