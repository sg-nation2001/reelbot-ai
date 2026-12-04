"""Rights-aware, metadata-only discovery of funny short-form videos.

The first provider is Wikimedia Commons. Results are candidates, never automatic
permission to republish. The source page and exact licence must be reviewed.
"""
from __future__ import annotations

from typing import Iterable
import requests

API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "REELBOT-AI/0.2 (rights-aware discovery; https://github.com/sg-nation2001/reelbot-ai)"

# Search terms include common multilingual labels so discovery is not restricted
# to English metadata. Wikimedia Commons itself remains the source of truth.
FUNNY_CATEGORIES = {
    "animals_and_pets": {
        "label": "Animals and pets",
        "terms": '"funny animal" OR "funny dog" OR "funny cat" OR "cute animal" OR perro OR gato OR hund OR katze OR chien OR chat OR 動物 OR 猫 OR 犬',
    },
    "funny_human_moments": {
        "label": "Funny human moments",
        "terms": '"funny people" OR "funny moment" OR "comic moment" OR humor OR humour OR comedia OR comédie OR lustig OR 笑い',
    },
    "unexpected_fails": {
        "label": "Unexpected fails",
        "terms": '"funny fail" OR blooper OR mishap OR pratfall OR accidente OR fail compilación OR 転倒',
    },
    "pranks_and_reactions": {
        "label": "Pranks and reactions",
        "terms": 'prank OR reaction OR surprise OR broma OR sorpresa OR streiche OR いたずら',
    },
    "comedy_and_skits": {
        "label": "Comedy and skits",
        "terms": 'comedy OR sketch OR skit OR comedian OR comedia OR comédie OR komödie OR コメディ',
    },
    "funny_babies_and_children": {
        "label": "Funny babies and children",
        "terms": 'baby OR toddler OR child OR children OR bebé OR bébé OR kleinkind OR 赤ちゃん',
    },
    "funny_sports_moments": {
        "label": "Funny sports moments",
        "terms": '"funny sports" OR sports blooper OR football blooper OR basketball blooper OR deporte OR sport',
    },
    "memes_and_voiceover_comedy": {
        "label": "Memes and voiceover comedy",
        "terms": 'meme OR parody OR satire OR voiceover OR dubbing OR parodia OR parodie OR ミーム',
    },
}


def _metadata_value(metadata: dict, key: str):
    item = metadata.get(key) or {}
    return item.get("value") if isinstance(item, dict) else None


def _is_video(info: dict) -> bool:
    mime = (info.get("mime") or "").lower()
    url = (info.get("url") or "").lower().split("?", 1)[0]
    return mime.startswith("video/") or url.endswith((".webm", ".ogv", ".ogg", ".mp4", ".m4v", ".mov"))


def _rights_record(source_url: str, metadata: dict) -> dict:
    from .rights import RightsEvidence, assess_license

    license_name = _metadata_value(metadata, "LicenseShortName")
    license_url = _metadata_value(metadata, "LicenseUrl")
    status, reason = assess_license(license_name, license_url)
    normalized = (license_name or "").lower()
    public_domain = "public domain" in normalized or "cc0" in normalized
    noncommercial = "nc" in normalized or "noncommercial" in normalized
    no_derivatives = "nd" in normalized or "no derivatives" in normalized
    attribution = not public_domain and status == "eligible_for_human_review"
    evidence = RightsEvidence(
        source_url=source_url,
        creator=_metadata_value(metadata, "Artist"),
        license_name=license_name,
        license_url=license_url,
        commercial_use=(True if status == "eligible_for_human_review" and not noncommercial else False if noncommercial else None),
        adaptations_allowed=(True if status == "eligible_for_human_review" and not no_derivatives else False if no_derivatives else None),
        attribution_required=attribution,
        audio_rights_verified=False,
        status=status,
        notes=reason + " Audio, embedded third-party material, personality/publicity and trademark rights are not verified. Human review is mandatory.",
    )
    return evidence.to_dict()


def search_commons(query: str, limit: int = 10, session=requests) -> list[dict]:
    """Search Commons for video files matching a user-supplied query."""
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"filetype:video {query}", "gsrnamespace": 6,
        "gsrlimit": max(1, min(limit, 50)),
        "prop": "imageinfo", "iiprop": "url|mime|extmetadata",
    }
    response = session.get(API, params=params, timeout=25,
                           headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    pages = response.json().get("query", {}).get("pages", {})
    results = []
    for page in pages.values():
        info = (page.get("imageinfo") or [{}])[0]
        if not _is_video(info):
            continue
        metadata = info.get("extmetadata") or {}
        source_url = info.get("descriptionurl") or ""
        results.append({
            "title": page.get("title"),
            "source_url": source_url,
            "media_url": info.get("url"),
            "mime_type": info.get("mime"),
            "rights": _rights_record(source_url, metadata),
            "download_allowed_by_this_app": False,
            "review_required": True,
        })
    return results


def discover_funny_videos(
    categories: Iterable[str] | None = None,
    limit_per_category: int = 5,
    session=requests,
) -> dict:
    """Discover candidate videos across the selected funny-content categories.

    This endpoint only returns source metadata. It never downloads or publishes.
    """
    selected = list(categories) if categories else list(FUNNY_CATEGORIES)
    unknown = sorted(set(selected) - set(FUNNY_CATEGORIES))
    if unknown:
        raise ValueError("Unknown categories: " + ", ".join(unknown))
    per_category = max(1, min(int(limit_per_category), 20))
    all_items, seen = [], set()
    category_results = {}
    for category in selected:
        spec = FUNNY_CATEGORIES[category]
        try:
            found = search_commons(spec["terms"], per_category, session=session)
        except requests.RequestException as exc:
            category_results[category] = {"label": spec["label"], "error": type(exc).__name__, "items": []}
            continue
        unique = []
        for item in found:
            key = item.get("source_url") or item.get("media_url")
            if not key or key in seen:
                continue
            seen.add(key)
            item["category"] = category
            item["category_label"] = spec["label"]
            item["language_scope"] = "all_languages_search_terms"
            unique.append(item)
            all_items.append(item)
        category_results[category] = {"label": spec["label"], "items": unique}
    return {
        "provider": "Wikimedia Commons",
        "mode": "metadata_only",
        "categories_requested": selected,
        "language_scope": "Multilingual search terms; source metadata may still be incomplete",
        "results_count": len(all_items),
        "rights_notice": "A result is only a candidate. Verify the source page, licence version, attribution, audio and third-party rights. No result is automatically cleared for upload.",
        "categories": category_results,
        "items": all_items,
    }
