import argparse
import json
from .discovery import search_commons, discover_funny_videos, FUNNY_CATEGORIES

def main():
    parser = argparse.ArgumentParser(description="REELBOT AI funny Shorts discovery")
    sub = parser.add_subparsers(dest="command", required=True)
    discover = sub.add_parser("discover")
    discover.add_argument("--query", required=True)
    discover.add_argument("--limit", type=int, default=10)
    funny = sub.add_parser("discover-funny")
    funny.add_argument("--categories", nargs="*", choices=list(FUNNY_CATEGORIES), default=None)
    funny.add_argument("--limit-per-category", type=int, default=5)
    args = parser.parse_args()
    if args.command == "discover":
        result = {"query": args.query, "items": search_commons(args.query, args.limit)}
    else:
        result = discover_funny_videos(args.categories, args.limit_per_category)
    print(json.dumps(result, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
