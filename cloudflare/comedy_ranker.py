"""Explainable metadata ranking for comedy discovery.

This is a candidate-prioritization heuristic, not a humour detector or rights
decision. Actual visual comedy verification remains a separate fail-closed AI
step over sampled frames; licence and human-rights review remain mandatory.
"""
from __future__ import annotations

import re

_WORDS = {
    "funny", "hilarious", "comedy", "comic", "joke", "prank", "fail",
    "fails", "blooper", "reaction", "laugh", "laughing", "laughter",
    "meme", "parody", "satire", "skit", "goofy", "silly", "amusing",
    "humor", "humour", "unexpected", "ridiculous", "oops", "embarrassing",
    "funniest", "lol", "standup", "stand-up",
}
_NEGATIVE = {
    "tutorial", "howto", "lecture", "lesson", "course", "news",
    "documentary", "review", "unboxing", "advertisement", "advert",
    "commercial", "promotion", "promo", "webinar", "productdemo",
    "birth", "medical", "surgery", "anatomy", "educational",
}
# Conservative title/description exclusions for material unsuitable for a
# general-audience comedy channel. These are metadata screens, not moderation.
_HARD_EXCLUDED = {
    "sex", "sexual", "porn", "pornography", "explicit", "erotic",
    "nude", "nudity", "genital", "penis", "vagina", "breast",
    "gore", "graphic", "corpse", "autopsy", "bloodshed",
    "weapon", "shooting", "suicide", "selfharm",
    "birth", "anatomy", "medical", "surgery",
}
_CATEGORY_WORDS = {
    "animals_and_pets": {"animal", "animals", "pet", "pets", "dog", "dogs", "cat", "cats", "puppy", "kitten"},
    "funny_human_moments": {"people", "human", "moment", "moments", "reaction", "laugh"},
    "unexpected_fails": {"fail", "fails", "blooper", "mishap", "oops", "accident"},
    "pranks_and_reactions": {"prank", "pranks", "reaction", "surprise", "surprised"},
    "comedy_and_skits": {"comedy", "comic", "skit", "sketch", "joke", "comedian"},
    "funny_babies_and_children": {"baby", "babies", "toddler", "child", "children", "kid", "kids"},
    "funny_sports_moments": {"sports", "sport", "football", "soccer", "basketball", "cricket", "blooper"},
    "memes_and_voiceover_comedy": {"meme", "memes", "parody", "satire", "voiceover", "dubbing"},
}


def _tokens(value: object) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", str(value or "").lower()))


def score_comedy_candidate(item: dict, selected_category: str = "") -> dict:
    """Return an explainable 0–100 metadata relevance score without auto-approval."""
    title = str(item.get("title") or "")
    description = str(item.get("description") or "")
    tags = str(item.get("tags") or item.get("category_label") or "")
    title_tokens = _tokens(title)
    all_tokens = title_tokens | _tokens(description) | _tokens(tags)
    positive_title = title_tokens & _WORDS
    positive_context = all_tokens & _WORDS
    negative_title = title_tokens & _NEGATIVE
    negative_context = all_tokens & _NEGATIVE
    category_terms = _CATEGORY_WORDS.get(selected_category or str(item.get("category") or ""), set())
    category_hits = all_tokens & category_terms

    score = 35
    reasons = []
    if positive_title:
        score += min(30, 12 + 5 * (len(positive_title) - 1))
        reasons.append("humour-related title terms")
    elif positive_context:
        score += 8
        reasons.append("humour-related description or tags")
    if category_hits:
        score += min(20, 8 + 4 * (len(category_hits) - 1))
        reasons.append("selected category match")
    if len(title_tokens) >= 3:
        score += 4
        reasons.append("descriptive title")
    if negative_title:
        score -= min(35, 18 + 5 * (len(negative_title) - 1))
        reasons.append("non-comedy intent in title")
    elif negative_context:
        score -= 8
        reasons.append("possible instructional or promotional content")
    if item.get("rights_status") == "rejected":
        score -= 20
        reasons.append("licence not eligible")
    if item.get("rights_status") == "trend_reference_only":
        reasons.append("reference only; not importable")
    score = max(0, min(100, score))
    if score >= 75:
        label = "strong metadata match"
    elif score >= 55:
        label = "possible metadata match"
    else:
        label = "weak metadata match"
    return {
        **item,
        "discovery_score": score,
        "discovery_score_label": label,
        "discovery_score_reasons": reasons or ["limited comedy metadata"],
        "discovery_score_type": "metadata_relevance_not_ai_verdict",
    }


def is_hard_excluded_candidate(item: dict) -> bool:
    """Reject obvious non-comedy/unsafe metadata before any automated queue."""
    text = " ".join(str(item.get(key) or "") for key in ("title", "description", "tags"))
    return bool(_tokens(text) & _HARD_EXCLUDED)


def rank_comedy_candidates(items: list[dict], selected_category: str = "") -> list[dict]:
    """Filter hard exclusions, then return stable, highest-relevance-first ordering."""
    safe_items = [item for item in items if not is_hard_excluded_candidate(item)]
    ranked = [score_comedy_candidate(item, selected_category) for item in safe_items]
    return sorted(
        ranked,
        key=lambda item: (
            -int(item["discovery_score"]),
            str(item.get("title") or "").casefold(),
            str(item.get("source_url") or ""),
        ),
    )
