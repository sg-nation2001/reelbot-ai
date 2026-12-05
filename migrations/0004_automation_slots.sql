-- Idempotent minute scheduler queue. A queued slot is not a published video.
CREATE TABLE IF NOT EXISTS automation_slots (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  slot_key TEXT NOT NULL UNIQUE,
  local_date TEXT NOT NULL,
  local_time TEXT NOT NULL,
  timezone TEXT NOT NULL,
  mode TEXT NOT NULL CHECK (mode IN ('automatic','approval')),
  status TEXT NOT NULL DEFAULT 'waiting_for_content'
    CHECK (status IN ('waiting_for_content','awaiting_approval','ready','published','skipped','failed')),
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  notes TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_automation_slots_date_status
  ON automation_slots(local_date, status, local_time);
