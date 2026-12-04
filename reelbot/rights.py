"""Conservative licence triage. This is not legal advice or a rights guarantee."""
from dataclasses import dataclass, asdict
from typing import Optional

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
    """Allowlist only licences that can support commercial reuse and adaptation.

    This is a preliminary label check only. The original file page and all
    third-party rights still require human verification.
    """
    if not name:
        return "rejected", "No explicit licence found."
    normalized = name.strip().lower().replace("_", "-")
    if any(term in normalized for term in ("by-nc", "noncommercial", "non-commercial", "by-nd", "no derivatives", "no-derivatives")):
        return "rejected", "NonCommercial or NoDerivatives terms are incompatible with this workflow."
    if "cc0" in normalized or "public domain" in normalized or "public-domain" in normalized:
        return "eligible_for_human_review", "CC0/Public Domain indication found; verify source record and all third-party rights."
    if "by-sa" in normalized or "attribution-sharealike" in normalized:
        return "eligible_for_human_review", "Attribution and ShareAlike obligations apply; verify exact version and compliance."
    if "cc-by" in normalized or "attribution" in normalized:
        return "eligible_for_human_review", "Attribution required; verify exact licence version and source evidence."
    return "rejected", "Licence is unknown or not on the allowlist."
