-- Local Windows production-agent heartbeat and throughput indicators.
CREATE TABLE IF NOT EXISTS production_agent_runtime (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  last_seen_at INTEGER NOT NULL DEFAULT 0,
  state TEXT NOT NULL DEFAULT 'not_connected',
  version TEXT NOT NULL DEFAULT '',
  queued_count INTEGER NOT NULL DEFAULT 0,
  rendered_count INTEGER NOT NULL DEFAULT 0,
  generated_today INTEGER NOT NULL DEFAULT 0,
  uploaded_today INTEGER NOT NULL DEFAULT 0,
  failed_today INTEGER NOT NULL DEFAULT 0,
  last_error TEXT NOT NULL DEFAULT ''
);
INSERT OR IGNORE INTO production_agent_runtime (id) VALUES (1);
