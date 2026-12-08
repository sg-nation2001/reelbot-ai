-- Targeted indexes for the warehouse admission and visual-audit hot paths.
-- These indexes reduce scanned rows; they do not increase the Cloudflare D1 quota.
CREATE INDEX IF NOT EXISTS idx_review_items_pending_category_duration
  ON review_items(review_status, category, duration_seconds, id);

CREATE INDEX IF NOT EXISTS idx_video_assets_audit_queue
  ON video_assets(status, created_at, review_item_id);

CREATE INDEX IF NOT EXISTS idx_audit_log_item_event_created
  ON audit_log(item_id, event_type, created_at DESC, id DESC);

CREATE INDEX IF NOT EXISTS idx_youtube_channels_enabled_slot
  ON youtube_channels(enabled, slot_number);
