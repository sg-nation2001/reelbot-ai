import argparse, json
from .discovery import search_commons

def main():
    parser = argparse.ArgumentParser(description="REELBOT AI metadata discovery")
    sub = parser.add_subparsers(dest="command", required=True)
    discover = sub.add_parser("discover")
    discover.add_argument("--query", required=True)
    discover.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    if args.command == "discover":
        print(json.dumps(search_commons(args.query, args.limit), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
