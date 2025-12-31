from __future__ import annotations

import argparse
import json
import sys

from .gumtree import fetch_listings
from .meili import MeilisearchClient


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Index Gumtree.com listings into Meilisearch.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    index_parser = subparsers.add_parser("index", help="Fetch Gumtree results and index them.")
    index_parser.add_argument("query", help="Search keywords for Gumtree.com")
    index_parser.add_argument("--pages", type=int, default=1, help="Number of result pages to fetch")
    index_parser.add_argument(
        "--index",
        dest="index_name",
        default="gumtree",
        help="Meilisearch index name",
    )

    search_parser = subparsers.add_parser("search", help="Query the Meilisearch index.")
    search_parser.add_argument("query", help="Search query")
    search_parser.add_argument(
        "--index",
        dest="index_name",
        default="gumtree",
        help="Meilisearch index name",
    )
    search_parser.add_argument("--limit", type=int, default=20, help="Max results to return")

    return parser


def cmd_index(args: argparse.Namespace) -> int:
    listings = fetch_listings(args.query, max_pages=args.pages)
    if not listings:
        print("No listings found. Gumtree.com may be blocking requests.", file=sys.stderr)
        return 2

    client = MeilisearchClient()
    task = client.index_listings(listings, args.index_name)
    print(json.dumps(task, indent=2))
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    client = MeilisearchClient()
    results = client.search(args.index_name, args.query, limit=args.limit)
    print(json.dumps(results, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "index":
        return cmd_index(args)
    if args.command == "search":
        return cmd_search(args)

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
