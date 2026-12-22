"""Read-only arXiv Atom API client. No credentials or third-party packages required."""

from __future__ import annotations

import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Iterable

from .models import ResearchItem

ATOM = "http://www.w3.org/2005/Atom"
ARXIV = "http://arxiv.org/schemas/atom"


class ResearchSourceError(RuntimeError):
    """Raised when a research source cannot be queried or parsed."""


def _text(parent: ET.Element, path: str) -> str:
    node = parent.find(path, {"a": ATOM, "arxiv": ARXIV})
    return " ".join("".join(node.itertext()).split()) if node is not None else ""


def _clean_id(raw: str) -> str:
    return raw.rstrip("/").split("/abs/")[-1]


def parse_arxiv_feed(xml_payload: bytes) -> list[ResearchItem]:
    """Parse an arXiv Atom feed into normalized records."""
    try:
        root = ET.fromstring(xml_payload)
    except ET.ParseError as exc:
        raise ResearchSourceError(f"The arXiv response was not valid XML: {exc}") from exc

    items: list[ResearchItem] = []
    for entry in root.findall("a:entry", {"a": ATOM}):
        raw_id = _text(entry, "a:id")
        if not raw_id:
            continue
        categories = [
            node.attrib.get("term", "")
            for node in entry.findall("a:category", {"a": ATOM})
            if node.attrib.get("term")
        ]
        primary = entry.find("arxiv:primary_category", {"arxiv": ARXIV})
        links = entry.findall("a:link", {"a": ATOM})
        abs_url = next(
            (node.attrib.get("href", "") for node in links if node.attrib.get("rel") == "alternate"),
            f"https://arxiv.org/abs/{_clean_id(raw_id)}",
        )
        items.append(
            ResearchItem(
                id=_clean_id(raw_id),
                title=_text(entry, "a:title"),
                summary=_text(entry, "a:summary"),
                authors=[_text(author, "a:name") for author in entry.findall("a:author", {"a": ATOM})],
                published=_text(entry, "a:published"),
                updated=_text(entry, "a:updated"),
                url=abs_url,
                categories=categories,
                primary_category=primary.attrib.get("term", "") if primary is not None else "",
            )
        )
    return items


def fetch_arxiv(query: str, max_results: int = 30, *, timeout: float = 20.0, pause: float = 0.0) -> list[ResearchItem]:
    """Fetch records from arXiv. Query syntax follows the arXiv API search_query field."""
    if not query.strip():
        raise ValueError("A non-empty arXiv query is required")
    if not 1 <= max_results <= 100:
        raise ValueError("max_results must be between 1 and 100")
    if pause > 0:
        time.sleep(pause)
    params = urllib.parse.urlencode(
        {"search_query": query, "start": 0, "max_results": max_results, "sortBy": "submittedDate", "sortOrder": "descending"}
    )
    request = urllib.request.Request(
        f"https://export.arxiv.org/api/query?{params}",
        headers={"User-Agent": "OPTIC-Research-Monitor/0.1 (read-only research discovery)"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read(5_000_001)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ResearchSourceError(f"Could not reach arXiv: {exc}") from exc
    if len(payload) > 5_000_000:
        raise ResearchSourceError("The arXiv response exceeded the 5 MB safety limit")
    return parse_arxiv_feed(payload)


def score_relevance(items: Iterable[ResearchItem], keywords: list[str]) -> list[ResearchItem]:
    """Apply a transparent keyword score; this is triage, not scientific validation."""
    normalized = [word.casefold().strip() for word in keywords if word.strip()]
    for item in items:
        haystack = f"{item.title} {item.summary} {' '.join(item.categories)}".casefold()
        matched = [word for word in normalized if re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", haystack)]
        item.relevance_reasons = matched
        item.relevance_score = min(100, round(100 * len(matched) / max(1, len(normalized)))) if normalized else 0
    return list(items)
