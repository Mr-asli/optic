"""Command-line interface for the standalone OPTIC Research Monitor."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .arxiv import ResearchSourceError, fetch_arxiv, score_relevance
from .dashboard import render_dashboard
from .storage import load_snapshot, save_snapshot

DEFAULT_KEYWORDS = [
    "memory consolidation", "long-term memory", "continual learning", "agent memory",
    "retrieval augmented generation", "reasoning", "planning", "metacognition",
]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="optic-research", description="Standalone research discovery and dashboard utility.")
    parser.add_argument("--version", action="version", version=f"OPTIC Research Monitor {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("fetch", help="Fetch arXiv records and create JSON + HTML outputs")
    run.add_argument("--query", default="(all:agent OR all:memory OR all:reasoning)", help="arXiv search_query expression")
    run.add_argument("--max-results", type=int, default=30)
    run.add_argument("--output-dir", type=Path, default=Path("research-output"))
    run.add_argument("--keywords", nargs="*", default=DEFAULT_KEYWORDS, help="Transparent keyword scoring terms")
    dashboard = commands.add_parser("dashboard", help="Build a browser dashboard from an existing JSON snapshot")
    dashboard.add_argument("snapshot", type=Path)
    dashboard.add_argument("--output", type=Path, default=Path("research-dashboard.html"))
    validate = commands.add_parser("validate", help="Validate a JSON research snapshot")
    validate.add_argument("snapshot", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "fetch":
            records = score_relevance(fetch_arxiv(args.query, args.max_results), args.keywords)
            json_path = save_snapshot(records, args.output_dir / "research.json", query=args.query)
            snapshot = load_snapshot(json_path)
            html_path = render_dashboard(snapshot, args.output_dir / "index.html")
            print(f"Fetched {len(records)} records from arXiv.")
            print(f"JSON: {json_path.resolve()}")
            print(f"Dashboard: {html_path.resolve()}")
            print("Open index.html in a browser. The dashboard is self-contained and works offline.")
            return 0
        if args.command == "dashboard":
            snapshot = load_snapshot(args.snapshot)
            output = render_dashboard(snapshot, args.output)
            print(f"Dashboard: {output.resolve()}")
            return 0
        if args.command == "validate":
            snapshot = load_snapshot(args.snapshot)
            print(f"Valid snapshot: {len(snapshot['items'])} records; schema v{snapshot['schema_version']}.")
            return 0
    except (OSError, ValueError, ResearchSourceError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 1
