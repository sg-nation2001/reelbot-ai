"""Metadata-only discovery from Wikimedia Commons."""
from urllib.parse import quote
import requests
from .rights import RightsEvidence, assess_license

API = "https://commons.wikimedia.org/w/api.php"

def search_commons(query: str, limit: int = 10) -> list[dict]:
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"filetype:video {query}", "gsrnamespace": 6,
        "gsrlimit": max(1, min(limit, 50)),
        "prop": "imageinfo", "iiprop": "url|extmetadata",
    }
    response = requests.get(API, params=params, timeout=25,
                             headers={"User-Agent": "REELBOT-AI/0.1 (rights-aware discovery; contact: configure-in-repo)"})
    response.raise_for_status()
    pages = response.json().get("query", {}).get("pages", {})
    results = []
    for page in pages.values():
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata") or {}
        def val(key):
            item = meta.get(key) or {}
            return item.get("value") if isinstance(item, dict) else None
        license_name = val("LicenseShortName")
        license_url = val("LicenseUrl")
        status, reason = assess_license(license_name, license_url)
        source_url = info.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/Special:FilePath/{quote(page.get('title',''))}"
        evidence = RightsEvidence(
            source_url=source_url, creator=val("Artist"),
            license_name=license_name, license_url=license_url,
            commercial_use=None if status == "rejected" else True,
            adaptations_allowed=None if status == "rejected" else True,
            attribution_required=("by" in (license_name or "").lower()),
            status=status, notes=reason + " Audio and other embedded rights are not verified."
        )
        results.append({
            "title": page.get("title"), "source_url": source_url,
            "thumbnail_or_file_url": info.get("url"),
            "rights": evidence.to_dict()
        })
    return results
