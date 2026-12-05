from reelbot import production_agent as agent


def test_production_database_initializes_daily_counters(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "DB_PATH", tmp_path / "production.db")
    agent.init_production_db()
    counts = agent._daily_counts()
    assert counts == {"generated": 0, "uploaded": 0, "failed": 0, "last_uploaded_at": 0}


def test_owner_originals_require_explicit_rights_confirmation(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "DB_PATH", tmp_path / "production.db")
    monkeypatch.setattr(agent, "ORIGINALS", tmp_path / "originals")
    agent.ORIGINALS.mkdir()
    (agent.ORIGINALS / "RIGHTS_CONFIRMED.txt").write_text("TEMPLATE ONLY", encoding="utf-8")
    (agent.ORIGINALS / "funny_clip.mp4").write_bytes(b"not a real video")
    assert agent.enqueue_owner_originals() == 0


def test_owner_originals_queue_after_explicit_confirmation(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "DB_PATH", tmp_path / "production.db")
    monkeypatch.setattr(agent, "ORIGINALS", tmp_path / "originals")
    agent.init_production_db()
    agent.ORIGINALS.mkdir()
    (agent.ORIGINALS / "RIGHTS_CONFIRMED.txt").write_text(
        "I CONFIRM I OWN OR HAVE COMMERCIAL PERMISSION FOR EVERY FILE IN THIS FOLDER",
        encoding="utf-8",
    )
    (agent.ORIGINALS / "funny_clip.mp4").write_bytes(b"local original test fixture")
    assert agent.enqueue_owner_originals() == 1
    assert agent.enqueue_owner_originals() == 0


def test_daily_upload_counter_tracks_last_upload(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "DB_PATH", tmp_path / "production.db")
    agent.init_production_db()
    agent._bump_daily("uploaded")
    counts = agent._daily_counts()
    assert counts["uploaded"] == 1
    assert counts["last_uploaded_at"] > 0
