"""Crossref works-metadata adapter; abstracts are normalized as plain text."""
from __future__ import annotations

import http.client
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Any

from ..errors import ResearchSourceError
from ..models import ResearchItem
from ..constants import MAX_RESEARCH_RECORDS, MAX_SOURCE_RESPONSE_BYTES


class _PlainTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _plain_text(value: str) -> str:
    parser = _PlainTextParser()
    try:
        parser.feed(value)
        parser.close()
    except Exception as exc:
        raise ResearchSourceError("Crossref abstract contained malformed markup") from exc
    return " ".join(" ".join(parser.parts).split())


def _date(value: Any) -> str:
    if not isinstance(value, dict):
        return "unknown"
    parts = value.get("date-parts")
    if not isinstance(parts, list) or not parts or not isinstance(parts[0], list) or not parts[0]:
        return "unknown"
    try:
        year = int(parts[0][0])
        month = int(parts[0][1]) if len(parts[0]) > 1 else 1
        day = int(parts[0][2]) if len(parts[0]) > 2 else 1
        from datetime import date
        return date(year, month, day).isoformat()
    except (TypeError, ValueError, OverflowError):
        return "unknown"


def parse_crossref_payload(payload: bytes) -> list[ResearchItem]:
    if not isinstance(payload, bytes):
        raise TypeError("Crossref response payload must be bytes")
    if len(payload) > MAX_SOURCE_RESPONSE_BYTES:
        raise ResearchSourceError("The Crossref response exceeded the 5 MB safety limit")
    try:
        document = json.loads(payload.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ResearchSourceError(f"The Crossref response was not valid JSON: {exc}") from exc
    message = document.get("message") if isinstance(document, dict) else None
    entries = message.get("items") if isinstance(message, dict) else None
    if not isinstance(entries, list):
        raise ResearchSourceError("The Crossref response did not contain a works list")

    if len(entries) > MAX_RESEARCH_RECORDS:
        raise ResearchSourceError(f"Crossref response contains more than {MAX_RESEARCH_RECORDS} records")
    items: list[ResearchItem] = []
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        doi = entry.get("DOI")
        titles = entry.get("title")
        if not isinstance(doi, str) or not doi.strip() or not isinstance(titles, list) or not titles:
            continue
        identifier = doi.strip().lower()
        if identifier in seen:
            continue
        seen.add(identifier)
        title = str(titles[0]).strip()
        if not title:
            continue
        authors = []
        raw_authors = entry.get("author", [])
        for author in raw_authors if isinstance(raw_authors, list) else []:
            if not isinstance(author, dict):
                continue
            name = " ".join(str(author.get(part, "")).strip() for part in ("given", "family")).strip()
            if name:
                authors.append(name)
        published = _date(entry.get("published-online") or entry.get("published-print") or entry.get("published"))
        updated = _date(entry.get("updated"))
        if updated == "unknown":
            updated = published
        abstract = entry.get("abstract", "")
        subjects = entry.get("subject", [])
        categories = [str(subject) for subject in subjects if isinstance(subject, str)] if isinstance(subjects, list) else []
        items.append(ResearchItem(
            id=identifier,
            title=title,
            summary=_plain_text(str(abstract)) if abstract else "",
            authors=authors,
            published=published,
            updated=updated,
            url=f"https://doi.org/{urllib.parse.quote(identifier, safe='/:')}",
            categories=categories,
            primary_category=categories[0] if categories else "",
            source="Crossref",
        ))
    return items


class CrossrefSource:
    name = "Crossref"

    def fetch(self, query: str, max_results: int = 30, *, timeout: float = 20.0,
              pause: float = 0.0) -> list[ResearchItem]:
        if not isinstance(query, str) or not query.strip() or len(query) > 512:
            raise ValueError("Crossref query must be non-empty text of at most 512 characters")
        if isinstance(max_results, bool) or not isinstance(max_results, int) or not 1 <= max_results <= 100:
            raise ValueError("max_results must be an integer from 1 to 100")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or not 0 < timeout <= 180:
            raise ValueError("timeout must be greater than 0 and at most 180 seconds")
        if isinstance(pause, bool) or not isinstance(pause, (int, float)) or not math.isfinite(pause) or not 0 <= pause <= 60:
            raise ValueError("pause must be between 0 and 60 seconds")
        if pause:
            time.sleep(pause)
        params = urllib.parse.urlencode({
            "query.bibliographic": query,
            "rows": max_results,
            "select": "DOI,title,author,published,published-online,published-print,updated,URL,abstract,subject",
            "sort": "published",
            "order": "desc",
        })
        request = urllib.request.Request(
            f"https://api.crossref.org/works?{params}",
            headers={"User-Agent": "OPTIC-Research-Monitor/0.2 (+https://github.com/Mr-asli/optic; read-only)"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read(MAX_SOURCE_RESPONSE_BYTES + 1)
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError) as exc:
            raise ResearchSourceError(f"Could not reach Crossref: {exc}") from exc
        if len(raw) > MAX_SOURCE_RESPONSE_BYTES:
            raise ResearchSourceError("The Crossref response exceeded the 5 MB safety limit")
        return parse_crossref_payload(raw)
