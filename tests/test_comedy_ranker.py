from cloudflare.comedy_ranker import rank_comedy_candidates, score_comedy_candidate


def test_comedy_title_and_category_rank_above_generic_tutorial():
    candidates = [
        {"title": "Complete dog training tutorial", "category": "animals_and_pets"},
        {"title": "Funny dog reaction makes everyone laugh", "category": "animals_and_pets"},
    ]
    ranked = rank_comedy_candidates(candidates, "animals_and_pets")
    assert ranked[0]["title"].startswith("Funny dog")
    assert ranked[0]["discovery_score"] > 0


def test_score_is_bounded_and_explained():
    result = score_comedy_candidate(
        {"title": "Hilarious unexpected prank fail", "category": "pranks_and_reactions"},
        "pranks_and_reactions",
    )
    assert 0 <= result["discovery_score"] <= 100
    assert result["discovery_score_type"] == "metadata_relevance_not_ai_verdict"
    assert result["discovery_score_reasons"]


def test_licence_rejection_lowers_rank_but_does_not_clear_any_candidate():
    clean = score_comedy_candidate({"title": "Funny cat reaction"}, "animals_and_pets")
    restricted = score_comedy_candidate(
        {"title": "Funny cat reaction", "rights_status": "rejected"},
        "animals_and_pets",
    )
    assert restricted["discovery_score"] < clean["discovery_score"]
    assert restricted["rights_status"] == "rejected"


def test_hard_exclusions_remove_non_comedy_and_unsafe_metadata():
    candidates = [
        {"title": "Funny cat reaction", "source_url": "https://example.test/a"},
        {"title": "Cat birth video", "source_url": "https://example.test/b"},
        {"title": "Dog anatomy close-up", "source_url": "https://example.test/c"},
    ]
    ranked = rank_comedy_candidates(candidates, "animals_and_pets")
    assert [item["source_url"] for item in ranked] == ["https://example.test/a"]


def test_strict_gate_rejects_general_entertainment_even_when_category_matches():
    candidates = [
        {"title": "Dog playing in the garden", "category": "animals_and_pets", "source_url": "https://example.test/a"},
        {"title": "Funny dog reaction makes everyone laugh", "category": "animals_and_pets", "source_url": "https://example.test/b"},
        {"title": "Amazing football skills", "category": "funny_sports_moments", "source_url": "https://example.test/c"},
        {"title": "Hilarious cricket blooper", "category": "funny_sports_moments", "source_url": "https://example.test/d"},
    ]
    ranked = rank_comedy_candidates(candidates, "animals_and_pets")
    assert [item["source_url"] for item in ranked] == ["https://example.test/b"]


def test_strict_gate_requires_comedy_signal_and_selected_category_match():
    candidates = [
        {"title": "Funny dog reaction", "category": "animals_and_pets", "source_url": "https://example.test/a"},
        {"title": "Funny football fail", "category": "funny_sports_moments", "source_url": "https://example.test/b"},
        {"title": "Beautiful dog video", "category": "animals_and_pets", "source_url": "https://example.test/c"},
    ]
    ranked = rank_comedy_candidates(candidates, "animals_and_pets")
    assert [item["source_url"] for item in ranked] == ["https://example.test/a"]
