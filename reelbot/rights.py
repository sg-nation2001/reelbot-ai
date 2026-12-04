"""Conservative licence triage. This is not legal advice or a rights guarantee."""
from dataclasses import dataclass, asdict
from typing import Optional
import re


@dataclass
class RightsEvidence:
    source_url: str
    creator: Optional[str]
    license_name: Optional[str]
    license_url: Optional[str]
    commercial_use: Optional[bool]
    adaptations_allowed: Optional[bool]
    attribution_required: Optional[bool]
    audio_rights_verified: bool = False
    status: str = "needs_review"
    notes: str = ""

    def to_dict(self):
        return asdict(self)


def assess_license(name: Optional[str], url: Optional[str] = None) -> tuple[str, str]:
    """Allowlist licences that can support commercial reuse and adaptation.

    Handles common Commons labels such as "CC BY 4.0" and "CC BY-SA 4.0".
    This is preliminary label triage only; the original file page, exact
    licence version, attribution and all third-party rights still need review.
    """
    if not name:
        return "rejected", "No explicit licence found."

    normalized = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    compact = normalized.replace("-", "")

    if any(term in compact for term in (
        "by-nc", "bynd", "noncommercial", "noncommercial",
        "noderivatives", "nocderivatives",
    )) or "by-nc" in normalized or "by-nd" in normalized:
        return "rejected", "NonCommercial or NoDerivatives terms are incompatible with this workflow."

    if "cc0" in compact or "publicdomain" in compact:
        return "eligible_for_human_review", "CC0/Public Domain indication found; verify source record and all third-party rights."

    if "by-sa" in normalized or "attributionsharealike" in compact:
        return "eligible_for_human_review", "Attribution and ShareAlike obligations apply; verify exact version and compliance."

    if "cc-by" in normalized or "creativecommonsattribution" in compact or "attribution" in compact:
        return "eligible_for_human_review", "Attribution required; verify exact licence version and source evidence."

    return "rejected", "Licence is unknown or not on the allowlist."
