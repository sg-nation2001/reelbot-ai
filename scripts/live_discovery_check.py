"""Live smoke check against Wikimedia Commons; no media is downloaded."""
from pathlib import Path
import sys

# Running a script by path puts scripts/, not the repository root, on sys.path.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from reelbot.discovery import search_commons


def main():
    items = search_commons('"cat"', limit=5)
    print(
        "Wikimedia Commons responded successfully; "
        f"video candidates returned: {len(items)}"
    )
    for item in items[:3]:
        print(
            f"- {item.get('title')} | {item.get('mime_type')} "
            f"| {item.get('source_url')}"
        )
    # A valid API response with zero results is reported, not treated as an outage.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
