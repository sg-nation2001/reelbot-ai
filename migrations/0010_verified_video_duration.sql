-- Store source-verified runtime so the publisher never claims an unmeasured or overlong Short.
ALTER TABLE review_items ADD COLUMN duration_seconds REAL;
CREATE INDEX IF NOT EXISTS idx_review_items_publish_duration
  ON review_items(review_status, duration_seconds, reviewed_at);
