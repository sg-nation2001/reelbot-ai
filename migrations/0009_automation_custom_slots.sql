-- One-time Automation Studio briefs. These are prompts only; they do not create video assets.
CREATE TABLE IF NOT EXISTS automation_custom_slots (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  requested_date TEXT NOT NULL,
  requested_time TEXT NOT NULL,
  timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata',
  category_key TEXT NOT NULL,
  custom_prompt TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'scheduled',
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_automation_custom_slots_due
  ON automation_custom_slots(status, requested_date, requested_time);
