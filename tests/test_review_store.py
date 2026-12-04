from reelbot.review_store import add_candidate, add_candidates, decide_item, get_item, list_queue

def candidate():
    return {
        "title": "Funny dog",
        "category": "animals_and_pets",
        "source_url": "https://commons.wikimedia.org/wiki/File:Funny_dog.webm",
        "media_url": "https://upload.wikimedia.org/example.webm",
        "rights": {
            "creator": "Creator",
            "license_name": "CC BY 4.0",
            "license_url": "https://creativecommons.org/licenses/by/4.0/",
            "status": "eligible_for_human_review",
            "notes": "Attribution required",
        },
    }

def test_add_and_deduplicate(tmp_path):
    db = str(tmp_path / "review.db")
    first = add_candidate(candidate(), db)
    second = add_candidate(candidate(), db)
    assert first["id"] == second["id"]
    assert len(list_queue("pending", db_path=db)) == 1

def test_approval_fails_closed_without_audio_and_third_party_checks(tmp_path):
    db = str(tmp_path / "review.db")
    item = add_candidate(candidate(), db)
    try:
        decide_item(item["id"], "approved", "owner", verify_audio=True, verify_third_party=False,
                    attribution_text="Creator, CC BY 4.0", db_path=db)
        assert False, "approval should fail"
    except ValueError:
        pass
    assert get_item(item["id"], db)["review_status"] == "pending"

def test_approval_requires_attribution(tmp_path):
    db = str(tmp_path / "review.db")
    item = add_candidate(candidate(), db)
    try:
        decide_item(item["id"], "approved", "owner", verify_audio=True, verify_third_party=True,
                    attribution_text="", db_path=db)
        assert False, "attribution should be required"
    except ValueError:
        pass

def test_reject_candidate(tmp_path):
    db = str(tmp_path / "review.db")
    item = add_candidate(candidate(), db)
    rejected = decide_item(item["id"], "rejected", "owner", notes="Rights unclear", db_path=db)
    assert rejected["review_status"] == "rejected"
