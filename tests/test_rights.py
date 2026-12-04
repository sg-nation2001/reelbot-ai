from reelbot.rights import assess_license

def test_cc0_is_reviewable():
    status, _ = assess_license("CC0 1.0")
    assert status == "eligible_for_human_review"

def test_cc_by_requires_review():
    status, _ = assess_license("CC BY 4.0")
    assert status == "eligible_for_human_review"

def test_noncommercial_rejected():
    status, _ = assess_license("CC BY-NC 4.0")
    assert status == "rejected"

def test_unknown_rejected():
    status, _ = assess_license(None)
    assert status == "rejected"
