from reelbot.publishing import PublishRequest, prepare_publish, validate_publish_request


def eligible_item():
    return {
        "review_status": "approved",
        "rights_status": "eligible_for_human_review",
        "audio_rights_verified": 1,
        "third_party_rights_verified": 1,
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
    }


def test_publish_preparation_requires_each_gate():
    result = prepare_publish(eligible_item(), PublishRequest("youtube", "Funny cat"), True)
    assert result["ready"] is True
    assert result["uploaded"] is False
    assert result["status"] == "prepared_not_published"


def test_publish_preparation_fails_closed_without_platform_approval():
    result = prepare_publish(eligible_item(), PublishRequest("youtube", "Funny cat"), False)
    assert result["ready"] is False
    assert any("approval" in error.lower() for error in result["errors"])
    assert result["uploaded"] is False


def test_rejected_rights_never_prepare():
    item = eligible_item()
    item["rights_status"] = "rejected"
    result = prepare_publish(item, PublishRequest("tiktok", "Clip"), True)
    assert result["ready"] is False


def test_request_validation():
    assert validate_publish_request(PublishRequest("myspace", "" ))
