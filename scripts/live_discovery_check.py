"""Live smoke check against Wikimedia Commons; no media is downloaded."""
from reelbot.discovery import search_commons

def main():
    items = search_commons('"cat"', limit=5)
    print(f"Wikimedia Commons responded successfully; video candidates returned: {len(items)}")
    for item in items[:3]:
        print(f"- {item.get('title')} | {item.get('mime_type')} | {item.get('source_url')}")
    # A valid API response with zero results is reported, not treated as an outage.
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
