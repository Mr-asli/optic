"""Command-line interface for the independent OPTIC Research Monitor."""
from __future__ import annotations

import argparse
import json
import os
import sys
import tomllib
from pathlib import Path

from . import __version__
from .arxiv import score_relevance
from .errors import ResearchSourceError
from .sources.arxiv import ArxivSource
from .sources.crossref import CrossrefSource
from .sources.openalex import OpenAlexSource
from .sources.semantic_scholar import SemanticScholarSource
from .dashboard import render_dashboard
from .github import GitHubPublishError, publish_snapshot
from .storage import load_snapshot, save_snapshot
from .tracking import ResearchChangeTracker
from optic_research_common.http import ResearchHTTPError

DEFAULT_QUERY = "(all:agent OR all:memory OR all:reasoning)"
DEFAULT_KEYWORDS = ["memory consolidation", "long-term memory", "continual learning", "agent memory",
                    "retrieval augmented generation", "reasoning", "planning", "metacognition",
                    "working memory", "episodic memory", "world model", "tool use"]
DEFAULT_CROSSREF_QUERY = "artificial intelligence agents memory reasoning cognitive architectures"
DEFAULT_CONFIG = Path("config/research.toml")

def _load_config(path: Path | None) -> dict:
    selected = DEFAULT_CONFIG if path is None else path
    if not selected.exists():
        if path is None and selected == DEFAULT_CONFIG:
            return {}
        raise FileNotFoundError(f"Research configuration file not found: {selected}")
    try:
        with selected.open("rb") as handle:
            payload = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ValueError(f"Could not read research configuration: {exc}") from exc
    section = payload.get("research", {})
    if not isinstance(section, dict):
        raise ValueError("research configuration section must be a table")
    if "source" in section and (not isinstance(section["source"], str) or section["source"] not in {"arxiv", "crossref", "openalex", "semantic-scholar"}):
        raise ValueError("research.source must be arxiv, crossref, openalex, or semantic-scholar")
    if "crossref_query" in section and (not isinstance(section["crossref_query"], str) or not section["crossref_query"].strip()):
        raise ValueError("research.crossref_query must be non-empty text")
    if "query" in section and (not isinstance(section["query"], str) or not section["query"].strip()):
        raise ValueError("research.query must be non-empty text")
    if "max_results" in section and (isinstance(section["max_results"], bool) or not isinstance(section["max_results"], int) or not 1 <= section["max_results"] <= 100):
        raise ValueError("research.max_results must be an integer from 1 to 100")
    if "request_timeout_seconds" in section and (isinstance(section["request_timeout_seconds"], bool) or not isinstance(section["request_timeout_seconds"], (int, float)) or not 0 < section["request_timeout_seconds"] <= 180):
        raise ValueError("research.request_timeout_seconds must be greater than 0 and at most 180")
    if "keywords" in section and (not isinstance(section["keywords"], list) or len(section["keywords"]) > 100 or not all(isinstance(item, str) and len(item) <= 120 for item in section["keywords"])):
        raise ValueError("research.keywords must be an array of at most 100 phrases, each at most 120 characters")
    if "minimum_issue_score" in section and (isinstance(section["minimum_issue_score"], bool) or not isinstance(section["minimum_issue_score"], int) or not 0 <= section["minimum_issue_score"] <= 100):
        raise ValueError("research.minimum_issue_score must be an integer from 0 to 100")
    if "maximum_issues_per_run" in section and (isinstance(section["maximum_issues_per_run"], bool) or not isinstance(section["maximum_issues_per_run"], int) or not 1 <= section["maximum_issues_per_run"] <= 20):
        raise ValueError("research.maximum_issues_per_run must be an integer from 1 to 20")
    return section

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="optic-research", description="Read-only research discovery and human-review utility.")
    parser.add_argument("--version", action="version", version=f"OPTIC Research Monitor {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    fetch = commands.add_parser("fetch", help="Fetch metadata from the selected source and create JSON + HTML outputs")
    fetch.add_argument("--config", type=Path)
    fetch.add_argument("--source", choices=("arxiv", "crossref", "openalex", "semantic-scholar"))
    fetch.add_argument("--query")
    fetch.add_argument("--max-results", type=int)
    fetch.add_argument("--timeout", type=float)
    fetch.add_argument("--pause", type=float, default=0.0)
    fetch.add_argument("--output-dir", type=Path, default=Path("research-output"))
    fetch.add_argument("--state-database", type=Path, help="SQLite database for durable change detection")
    fetch.add_argument("--disable-tracking", action="store_true", help="do not persist record history")
    fetch.add_argument("--keywords", nargs="*")
    dashboard = commands.add_parser("dashboard", help="Render a dashboard from an existing snapshot")
    dashboard.add_argument("snapshot", type=Path)
    dashboard.add_argument("--output", type=Path, default=Path("research-dashboard.html"))
    validate = commands.add_parser("validate", help="Validate a versioned JSON snapshot")
    validate.add_argument("snapshot", type=Path)
    publish = commands.add_parser("publish", help="Optionally publish high-relevance signals as GitHub Issues")
    publish.add_argument("snapshot", type=Path)
    publish.add_argument("--config", type=Path)
    publish.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", ""))
    publish.add_argument("--min-score", type=int)
    publish.add_argument("--max-issues", type=int)
    publish.add_argument("--timeout", type=float)
    return parser

def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "fetch":
            config = _load_config(args.config)
            source_name = args.source or config.get("source", "arxiv")
            query_default = (config.get("crossref_query", DEFAULT_CROSSREF_QUERY)
                             if source_name in {"crossref", "openalex", "semantic-scholar"}
                             else config.get("query", DEFAULT_QUERY))
            query = args.query if args.query is not None else query_default
            max_results = args.max_results if args.max_results is not None else config.get("max_results", 30)
            timeout = args.timeout if args.timeout is not None else config.get("request_timeout_seconds", 20.0)
            keywords = args.keywords if args.keywords is not None else config.get("keywords", DEFAULT_KEYWORDS)
            score_relevance([], keywords)  # Validate scoring configuration before making a network request.
            if source_name == "crossref":
                source = CrossrefSource()
            elif source_name == "openalex":
                source = OpenAlexSource(api_key=os.environ.get("OPENALEX_API_KEY"),
                                        mailto=os.environ.get("OPENALEX_MAILTO"))
            elif source_name == "semantic-scholar":
                source = SemanticScholarSource(api_key=os.environ.get("SEMANTIC_SCHOLAR_API_KEY"))
            else:
                source = ArxivSource()
            records = score_relevance(source.fetch(query, max_results, timeout=timeout, pause=args.pause), keywords)
            events = []
            if not args.disable_tracking:
                state_db = args.state_database or (args.output_dir / "monitor-state.sqlite3")
                events = ResearchChangeTracker(state_db).observe(records)
                (args.output_dir).mkdir(parents=True, exist_ok=True)
                (args.output_dir / "changes.json").write_text(
                    json.dumps([event.to_dict() for event in events], ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
            json_path = save_snapshot(records, args.output_dir / "research.json", query=query, source=source.name)
            snapshot = load_snapshot(json_path)
            html_path = render_dashboard(snapshot, args.output_dir / "index.html")
            print(f"Fetched {len(records)} records from {source.name}.")
            if not args.disable_tracking:
                counts = {kind: sum(event.change_type == kind for event in events) for kind in ("new", "updated")}
                print(f"Tracked changes: {counts['new']} new, {counts['updated']} updated.")
                print(f"Changes: {(args.output_dir / 'changes.json').resolve()}")
            print(f"JSON: {json_path.resolve()}")
            print(f"Dashboard: {html_path.resolve()}")
            return 0
        if args.command == "dashboard":
            output = render_dashboard(load_snapshot(args.snapshot), args.output)
            print(f"Dashboard: {output.resolve()}")
            return 0
        if args.command == "validate":
            snapshot = load_snapshot(args.snapshot)
            print(f"Valid snapshot: {len(snapshot['items'])} records; schema v{snapshot['schema_version']}.")
            return 0
        if args.command == "publish":
            config = _load_config(args.config)
            token = os.environ.get("OPTIC_RESEARCH_GITHUB_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
            min_score = args.min_score if args.min_score is not None else config.get("minimum_issue_score", 55)
            max_issues = args.max_issues if args.max_issues is not None else config.get("maximum_issues_per_run", 5)
            timeout = args.timeout if args.timeout is not None else config.get("request_timeout_seconds", 20.0)
            result = publish_snapshot(load_snapshot(args.snapshot), repository=args.repository, token=token,
                                       min_score=min_score, max_issues=max_issues, timeout=timeout)
            print(f"Published {result['created']} issue(s); skipped {result['skipped_duplicates']} duplicate(s).")
            return 0
    except (OSError, ValueError, ResearchSourceError, ResearchHTTPError, RuntimeError, GitHubPublishError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 1
