-- Daily inference-unit budget used as a conservative fallback when account analytics
-- are not connected. Two units are reserved before each vision check to cover
-- the initial inference plus one malformed-output retry.
CREATE TABLE IF NOT EXISTS quota_usage_daily (
  usage_date TEXT NOT NULL,
  metric TEXT NOT NULL,
  units INTEGER NOT NULL DEFAULT 0 CHECK (units >= 0),
  updated_at INTEGER NOT NULL,
  PRIMARY KEY (usage_date, metric)
);
CREATE INDEX IF NOT EXISTS idx_quota_usage_daily_date
  ON quota_usage_daily(usage_date, metric);
