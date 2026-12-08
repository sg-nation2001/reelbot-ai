-- Read-path indexes for the high-frequency warehouse and publisher queries.
-- These reduce D1 row scans without changing publishing or review decisions.
CREATE INDEX IF NOT EXISTS idx_audit_log_item_event_id
  ON audit_log(item_id, event_type, id DESC);

CREATE INDEX IF NOT EXISTS idx_video_assets_status_created_item
  ON video_assets(status, created_at, review_item_id);

CREATE INDEX IF NOT EXISTS idx_review_items_approved_rights_reviewed
  ON review_items(review_status, rights_status, reviewed_at, id);

CREATE INDEX IF NOT EXISTS idx_cloud_publish_jobs_item_status
  ON cloud_publish_jobs(review_item_id, status);

CREATE INDEX IF NOT EXISTS idx_automation_slots_mode_status_date_time
  ON automation_slots(mode, status, local_date, local_time, timezone);
