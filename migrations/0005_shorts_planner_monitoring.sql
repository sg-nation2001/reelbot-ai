-- REELBOT Shorts content preferences, one-time briefs and verified upload analytics.
ALTER TABLE automation_slots ADD COLUMN category_key TEXT NOT NULL DEFAULT 'comedy_and_skits';
ALTER TABLE automation_slots ADD COLUMN custom_prompt TEXT NOT NULL DEFAULT '';
ALTER TABLE automation_slots ADD COLUMN slot_type TEXT NOT NULL DEFAULT 'recurring';

CREATE TABLE IF NOT EXISTS automation_custom_slots (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  requested_date TEXT NOT NULL,
  requested_time TEXT NOT NULL,
  timezone TEXT NOT NULL,
  category_key TEXT NOT NULL,
  custom_prompt TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'scheduled'
    CHECK (status IN ('scheduled','due','generation_blocked','cancelled')),
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_custom_slots_due
  ON automation_custom_slots(requested_date, requested_time, status);

CREATE TABLE IF NOT EXISTS youtube_uploads (
  video_id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  category_key TEXT NOT NULL DEFAULT 'uncategorized',
  privacy_status TEXT NOT NULL,
  uploaded_at INTEGER NOT NULL,
  video_url TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_youtube_uploads_uploaded_at ON youtube_uploads(uploaded_at DESC);
