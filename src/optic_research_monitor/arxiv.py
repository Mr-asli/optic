"""Read-only arXiv Atom API client with bounded, defensive parsing."""
from __future__ import annotations

import http.client
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Iterable

from .constants import MAX_SOURCE_RESPONSE_BYTES
from .errors import ResearchSourceError
from .models import ResearchItem

ATOM = "http://www.w3.org/2005/Atom"
ARXIV = "http://arxiv.org/schemas/atom"
MAX_RESPONSE_BYTES = MAX_SOURCE_RESPONSE_BYTES

def _text(parent: ET.Element, path: str) -> str:
    node = parent.find(path, {"a": ATOM, "arxiv": ARXIV})
    return " ".join("".join(node.itertext()).split()) if node is not None else ""

def _clean_id(raw: str) -> str:
    return raw.rstrip("/").split("/abs/")[-1]

def parse_arxiv_feed(xml_payload: bytes) -> list[ResearchItem]:
    if not isinstance(xml_payload, bytes):
        raise TypeError("arXiv feed payload must be bytes")
    if len(xml_payload) > MAX_RESPONSE_BYTES:
        raise ResearchSourceError("The arXiv response exceeded the 5 MB safety limit")
    try:
        xml_text = xml_payload.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ResearchSourceError("The arXiv feed must use UTF-8 encoding") from exc
    upper = xml_text.upper()
    if "<!DOCTYPE" in upper or "<!ENTITY" in upper:
        raise ResearchSourceError("XML document types and entities are not accepted")
    try:
        root = ET.fromstring(xml_text)
    except (ET.ParseError, RecursionError) as exc:
        raise ResearchSourceError(f"The arXiv response was not valid XML: {exc}") from exc
    if root.tag != f"{{{ATOM}}}feed":
        raise ResearchSourceError("The response is not an arXiv Atom feed")
    entries = root.findall("a:entry", {"a": ATOM})
    if len(entries) > 100:
        raise ResearchSourceError("The arXiv feed contains more than 100 entries")
    items: list[ResearchItem] = []
    seen: set[str] = set()
    for entry in entries:
        raw_id = _text(entry, "a:id")
        if not raw_id:
            continue
        item_id = _clean_id(raw_id)
        if not item_id or item_id in seen:
            continue
        seen.add(item_id)
        categories = [node.attrib.get("term", "") for node in entry.findall("a:category", {"a": ATOM}) if node.attrib.get("term")]
        primary = entry.find("arxiv:primary_category", {"arxiv": ARXIV})
        links = entry.findall("a:link", {"a": ATOM})
        abs_url = next((node.attrib.get("href", "") for node in links if node.attrib.get("rel") == "alternate"),
                       f"https://arxiv.org/abs/{item_id.split('v')[0]}")
        if not abs_url.startswith("https://arxiv.org/"):
            abs_url = f"https://arxiv.org/abs/{item_id.split('v')[0]}"
        title = _text(entry, "a:title")
        if not title:
            continue
        items.append(ResearchItem(
            id=item_id, title=title, summary=_text(entry, "a:summary"),
            authors=[_text(author, "a:name") for author in entry.findall("a:author", {"a": ATOM}) if _text(author, "a:name")],
            published=_text(entry, "a:published"), updated=_text(entry, "a:updated"), url=abs_url,
            categories=categories, primary_category=primary.attrib.get("term", "") if primary is not None else "",
        ))
    return items

def fetch_arxiv(query: str, max_results: int = 30, *, timeout: float = 20.0, pause: float = 0.0) -> list[ResearchItem]:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("A non-empty arXiv query is required")
    if len(query) > 2_048:
        raise ValueError("arXiv query must not exceed 2048 characters")
    if isinstance(max_results, bool) or not isinstance(max_results, int) or not 1 <= max_results <= 100:
        raise ValueError("max_results must be between 1 and 100")
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0 or timeout > 180:
        raise ValueError("timeout must be greater than 0 and no more than 180 seconds")
    if isinstance(pause, bool) or not isinstance(pause, (int, float)) or not math.isfinite(pause) or pause < 0 or pause > 60:
        raise ValueError("pause must be between 0 and 60 seconds")
    if pause:
        time.sleep(pause)
    params = urllib.parse.urlencode({"search_query": query, "start": 0, "max_results": max_results,
                                     "sortBy": "submittedDate", "sortOrder": "descending"})
    request = urllib.request.Request(
        f"https://export.arxiv.org/api/query?{params}",
        headers={"User-Agent": "OPTIC-Research-Monitor/0.2 (+https://github.com/Mr-asli/optic; read-only)"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read(MAX_RESPONSE_BYTES + 1)
    except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError) as exc:
        raise ResearchSourceError(f"Could not reach arXiv: {exc}") from exc
    if len(payload) > MAX_RESPONSE_BYTES:
        raise ResearchSourceError("The arXiv response exceeded the 5 MB safety limit")
    return parse_arxiv_feed(payload)

def score_relevance(items: Iterable[ResearchItem], keywords: list[str]) -> list[ResearchItem]:
    if not isinstance(keywords, (list, tuple)) or len(keywords) > 100:
        raise ValueError("keywords must be a list of at most 100 phrases")
    if any(not isinstance(word, str) or len(word) > 120 for word in keywords):
        raise ValueError("each keyword must be text of at most 120 characters")
    normalized = list(dict.fromkeys(word.casefold().strip() for word in keywords if word.strip()))
    result = []
    for item in items:
        if len(result) >= 500:
            raise ValueError("relevance scoring cannot process more than 500 records")
        if not isinstance(item, ResearchItem):
            raise ValueError("relevance scoring accepts ResearchItem instances only")
        result.append(item)
    for item in result:
        haystack = f"{item.title} {item.summary} {' '.join(item.categories)}".casefold()
        matched = [word for word in normalized if re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", haystack)]
        item.relevance_reasons = matched
        item.relevance_score = round(100 * len(matched) / len(normalized)) if normalized else 0
    return result
