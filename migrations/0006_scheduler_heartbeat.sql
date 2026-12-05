-- Scheduler heartbeat for live health indicator.
CREATE TABLE IF NOT EXISTS automation_runtime (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  last_tick_at INTEGER NOT NULL,
  last_status TEXT NOT NULL,
  last_error TEXT NOT NULL DEFAULT ''
);
INSERT OR IGNORE INTO automation_runtime (id, last_tick_at, last_status, last_error)
VALUES (1, 0, 'not_started', '');
