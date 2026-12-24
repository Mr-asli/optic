"""Command-line interface for the independent research agent."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .arxiv import ArxivSource
from .engine import ResearchAgent
from .models import ProjectProfile
from .store import ResearchStore
from .sources import CrossrefResearchSource, OpenAlexResearchSource, SemanticScholarResearchSource


def _profile(path: Path) -> ProjectProfile:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("profile must be a JSON object")
        allowed = {"project_id", "mission", "research_areas", "current_capabilities", "open_questions", "constraints"}
        if set(raw) - allowed:
            raise ValueError("profile contains unknown fields")
        for key in ("research_areas", "current_capabilities", "open_questions", "constraints"):
            if key in raw and isinstance(raw[key], list):
                raw[key] = tuple(raw[key])
        return ProjectProfile(**raw)
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError) as exc:
        raise ValueError("could not load project profile") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="optic-research-agent")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="search, assess, and persist research candidates")
    run.add_argument("--profile", type=Path, required=True)
    run.add_argument("--database", type=Path, required=True)
    run.add_argument("--query", required=True)
    run.add_argument("--source", choices=("arxiv", "crossref", "openalex", "semantic-scholar"), default="arxiv")
    run.add_argument("--timeout", type=float, default=20.0)
    run.add_argument("--limit", type=int, default=20)
    review = sub.add_parser("review", help="record a human review decision")
    review.add_argument("--database", type=Path, required=True)
    review.add_argument("--item-id", required=True)
    review.add_argument("--status", choices=("reviewed", "accepted", "rejected", "deferred"), required=True)
    listing = sub.add_parser("list", help="list stored research assessments")
    listing.add_argument("--database", type=Path, required=True)
    listing.add_argument("--limit", type=int, default=50)
    listing.add_argument("--status", choices=("candidate", "reviewed", "accepted", "rejected", "deferred"))
    args = parser.parse_args(argv)
    try:
        store = ResearchStore(args.database)
        if args.command == "run":
            profile = _profile(args.profile)
            if isinstance(args.limit, bool) or not 1 <= args.limit <= 50:
                raise ValueError("--limit must be between 1 and 50")
            if not 0.1 <= args.timeout <= 180:
                raise ValueError("--timeout must be between 0.1 and 180 seconds")
            if args.source == "crossref":
                source = CrossrefResearchSource(mailto=None, timeout=args.timeout)
            elif args.source == "openalex":
                source = OpenAlexResearchSource(api_key=os.environ.get("OPENALEX_API_KEY"),
                                                mailto=os.environ.get("OPENALEX_MAILTO"), timeout=args.timeout)
            elif args.source == "semantic-scholar":
                source = SemanticScholarResearchSource(api_key=os.environ.get("SEMANTIC_SCHOLAR_API_KEY"),
                                                       timeout=args.timeout)
            else:
                source = ArxivSource(timeout=args.timeout)
            agent = ResearchAgent(profile, [source], store, max_items_per_source=args.limit)
            results = agent.run(args.query)
            print(json.dumps([{"id": x.item.item_id, "title": x.item.title, "url": x.item.url,
                "relevance": x.relevance, "matched_topics": x.matched_topics,
                "impact": x.potential_impact, "status": x.status} for x in results], ensure_ascii=False, indent=2))
        elif args.command == "review":
            store.set_status(args.item_id, args.status)
            print(f"Updated {args.item_id}: {args.status}")
        else:
            print(json.dumps(store.list_assessments(limit=args.limit, status=args.status), ensure_ascii=False, indent=2))
        return 0
    except (ValueError, RuntimeError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
