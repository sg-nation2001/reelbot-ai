-- Idempotent ten-channel YouTube connection schema. Safe to apply on every deployment.
CREATE TABLE IF NOT EXISTS youtube_channels (
  slot_number INTEGER PRIMARY KEY CHECK (slot_number BETWEEN 1 AND 10),
  channel_id TEXT NOT NULL UNIQUE,
  channel_title TEXT NOT NULL,
  channel_custom_url TEXT NOT NULL DEFAULT '',
  refresh_token_ciphertext TEXT NOT NULL,
  refresh_token_iv TEXT NOT NULL,
  enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0,1)),
  connected_at INTEGER NOT NULL,
  last_used_at INTEGER NOT NULL DEFAULT 0,
  cooldown_until INTEGER NOT NULL DEFAULT 0,
  last_error TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS youtube_oauth_states (
  state_hash TEXT PRIMARY KEY,
  slot_number INTEGER NOT NULL CHECK (slot_number BETWEEN 1 AND 10),
  session_hash TEXT NOT NULL,
  expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_youtube_oauth_states_expiry ON youtube_oauth_states(expires_at);
CREATE TABLE IF NOT EXISTS youtube_publish_assignments (
  job_id INTEGER PRIMARY KEY,
  channel_slot INTEGER NOT NULL CHECK (channel_slot BETWEEN 1 AND 10),
  assigned_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_youtube_publish_assignments_channel ON youtube_publish_assignments(channel_slot);
CREATE TABLE IF NOT EXISTS youtube_upload_channels (
  video_id TEXT PRIMARY KEY,
  channel_slot INTEGER NOT NULL CHECK (channel_slot BETWEEN 1 AND 10),
  uploaded_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_youtube_upload_channels_slot ON youtube_upload_channels(channel_slot, uploaded_at DESC);
