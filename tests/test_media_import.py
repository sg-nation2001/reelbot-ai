from reelbot.media_import import import_approved_video, _validate_url
import pytest

def approved_item():
    return {
        "id": 7,
        "review_status": "approved",
        "rights_status": "eligible_for_human_review",
        "audio_rights_verified": 1,
        "third_party_rights_verified": 1,
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "media_url": "https://upload.wikimedia.org/wikipedia/commons/a/a1/example.webm",
        "source_url": "https://commons.wikimedia.org/wiki/File:example.webm",
    }

def test_import_requires_approved_item(tmp_path):
    item = approved_item()
    item["review_status"] = "pending"
    with pytest.raises(ValueError, match="not been approved"):
        import_approved_video(item, str(tmp_path))

def test_import_rejects_external_host():
    with pytest.raises(ValueError, match="upload.wikimedia.org"):
        _validate_url("https://example.com/video.mp4")

def test_import_rejects_non_video_extension():
    with pytest.raises(ValueError, match="video extension"):
        _validate_url("https://upload.wikimedia.org/file.jpg")

def test_import_accepts_commons_video_url():
    assert _validate_url("https://upload.wikimedia.org/a/b/video.webm") == ".webm"
