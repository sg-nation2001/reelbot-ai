-- REELBOT AI automation mode and safety configuration. Settings only; no publisher job is activated by this schema.
CREATE TABLE IF NOT EXISTS automation_settings (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  settings_json TEXT NOT NULL,
  updated_at INTEGER NOT NULL,
  updated_by TEXT NOT NULL DEFAULT 'owner'
);
INSERT OR IGNORE INTO automation_settings (id, settings_json, updated_at, updated_by)
VALUES (1, '{"mode":"manual","daily_limit":2,"timezone":"Asia/Kolkata","times":["10:00","18:00"],"approval_lead_minutes":30,"candidate_limit":5,"discovery_interval_hours":6,"pause_on_error":true,"notify_admin":true,"emergency_stop":false}', unixepoch(), 'system');
