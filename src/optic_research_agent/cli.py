"""Command-line interface for the independent, read-only research agent."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
import sys
import tempfile
from pathlib import Path

from .arxiv import ArxivSource
from .engine import ResearchAgent
from .models import Assessment, ProjectProfile, json_value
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


def _make_source(name: str, timeout: float):
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or not 0.1 <= timeout <= 180:
        raise ValueError("--timeout must be between 0.1 and 180 seconds")
    if name == "crossref":
        return CrossrefResearchSource(mailto=None, timeout=timeout)
    if name == "openalex":
        return OpenAlexResearchSource(api_key=os.environ.get("OPENALEX_API_KEY"),
                                      mailto=os.environ.get("OPENALEX_MAILTO"), timeout=timeout)
    if name == "semantic-scholar":
        return SemanticScholarResearchSource(api_key=os.environ.get("SEMANTIC_SCHOLAR_API_KEY"),
                                             timeout=timeout)
    if name == "arxiv":
        return ArxivSource(timeout=timeout)
    raise ValueError("unsupported research source")


def _assessment_to_dict(assessment: Assessment) -> dict:
    item = assessment.item
    return {
        "item": {
            "id": item.item_id,
            "title": item.title,
            "abstract": item.abstract,
            "url": item.url,
            "source": item.source,
            "published_at": item.published_at,
            "authors": list(item.authors),
            "metadata": json_value(item.metadata),
        },
        "assessment": {
            "relevance": assessment.relevance,
            "matched_topics": list(assessment.matched_topics),
            "summary": assessment.summary,
            "potential_impact": assessment.potential_impact,
            "risks": list(assessment.risks),
            "suggested_experiments": list(assessment.suggested_experiments),
            "confidence": assessment.confidence,
            "status": assessment.status,
            "created_at": assessment.created_at,
        },
    }


def _write_json_atomic(path: Path, payload: str) -> None:
    """Write a complete JSON document without exposing a partial destination."""
    path = path.expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}.", suffix=".tmp", delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            handle.write(payload)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
        temporary_path = None
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="optic-research-agent")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="search one explicit query and persist research candidates")
    run.add_argument("--profile", type=Path, required=True)
    run.add_argument("--database", type=Path, required=True)
    run.add_argument("--query", required=True)
    run.add_argument("--source", choices=("arxiv", "crossref", "openalex", "semantic-scholar"), default="arxiv")
    run.add_argument("--timeout", type=float, default=20.0)
    run.add_argument("--limit", type=int, default=20)

    cycle = sub.add_parser("cycle", help="run a bounded cycle over the profile's research agenda")
    cycle.add_argument("--profile", type=Path, required=True)
    cycle.add_argument("--database", type=Path, required=True)
    cycle.add_argument("--source", choices=("arxiv", "crossref", "openalex", "semantic-scholar"), default="arxiv")
    cycle.add_argument("--timeout", type=float, default=20.0)
    cycle.add_argument("--limit", type=int, default=20, help="maximum results per planned query")
    cycle.add_argument("--max-queries", type=int, default=10)
    cycle.add_argument("--output", type=Path, help="optional atomic JSON output path; defaults to stdout")

    review = sub.add_parser("review", help="record a human review decision")
    review.add_argument("--database", type=Path, required=True)
    review.add_argument("--item-id", required=True)
    review.add_argument("--status", choices=("reviewed", "accepted", "rejected", "deferred"), required=True)
    review.add_argument("--reviewer", default="unspecified")
    review.add_argument("--rationale", default="No rationale was supplied by the caller.")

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
            source = _make_source(args.source, args.timeout)
            agent = ResearchAgent(profile, [source], store, max_items_per_source=args.limit)
            results = agent.run(args.query)
            # Preserve the established flat JSON shape for existing `run` callers.
            print(json.dumps([{
                "id": item.item.item_id,
                "title": item.item.title,
                "url": item.item.url,
                "relevance": item.relevance,
                "matched_topics": list(item.matched_topics),
                "impact": item.potential_impact,
                "status": item.status,
            } for item in results], ensure_ascii=False, indent=2))
        elif args.command == "cycle":
            profile = _profile(args.profile)
            if isinstance(args.limit, bool) or not 1 <= args.limit <= 50:
                raise ValueError("--limit must be between 1 and 50")
            if isinstance(args.max_queries, bool) or not 1 <= args.max_queries <= 50:
                raise ValueError("--max-queries must be between 1 and 50")
            source = _make_source(args.source, args.timeout)
            agent = ResearchAgent(profile, [source], store, max_items_per_source=args.limit)
            query_plan = agent.plan_queries(max_queries=args.max_queries)
            results = agent.run_cycle(max_queries=args.max_queries)
            payload = {
                "schema_version": 1,
                "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "profile_id": profile.project_id,
                "source": args.source,
                "queries": list(query_plan),
                "result_count": len(results),
                "results": [_assessment_to_dict(item) for item in results],
                "limitations": [
                    "Relevance is a transparent triage signal, not a scientific-quality or truth score.",
                    "Retrieved metadata and abstracts may be incomplete or incorrect.",
                    "All candidates require human review before influencing OPTIC design or knowledge.",
                ],
            }
            serialized = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)
            if args.output is None:
                print(serialized)
            else:
                _write_json_atomic(args.output, serialized)
                print(f"Saved {len(results)} candidate assessments to {args.output}")
        elif args.command == "review":
            store.set_status(args.item_id, args.status, reviewer=args.reviewer, rationale=args.rationale)
            print(f"Updated {args.item_id}: {args.status}")
        else:
            print(json.dumps(store.list_assessments(limit=args.limit, status=args.status), ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
