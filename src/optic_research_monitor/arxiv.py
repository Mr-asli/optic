"""Read-only arXiv Atom API client with bounded, defensive parsing."""
from __future__ import annotations

import http.client
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from xml.parsers import expat

from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException
from typing import Any, Iterable

from .constants import MAX_SOURCE_RESPONSE_BYTES
from .errors import ResearchSourceError
from .models import ResearchItem

ATOM = "http://www.w3.org/2005/Atom"
ARXIV = "http://arxiv.org/schemas/atom"
MAX_RESPONSE_BYTES = MAX_SOURCE_RESPONSE_BYTES
_MAX_XML_DEPTH = 64
_MAX_XML_ELEMENTS = 50_000
_ARXIV_ID = re.compile(
    r"(?:[0-9]{2}(?:0[1-9]|1[0-2])\.[0-9]{4,5}|"
    r"[A-Za-z][A-Za-z0-9]*(?:[.-][A-Za-z0-9]+)*/[0-9]{7})(?:v[1-9][0-9]*)?\Z"
)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Reject redirects from the fixed arXiv API endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl) -> None:
        return None


def _open_no_redirect(request: urllib.request.Request, timeout: float):
    """Open an arXiv request without following any HTTP redirect."""
    opener = urllib.request.build_opener(_NoRedirect)
    return opener.open(request, timeout=timeout)

class _XMLSafetyLimitError(ValueError):
    """Raised when an arXiv XML payload exceeds structural safety bounds."""


def _preflight_xml_structure(xml_text: str) -> None:
    """Bound XML nesting and element count before ElementTree allocates a tree."""
    parser = expat.ParserCreate()
    depth = 0
    element_count = 0

    def start_element(name: str, attributes: dict[str, str]) -> None:
        nonlocal depth, element_count
        depth += 1
        element_count += 1
        if depth > _MAX_XML_DEPTH:
            raise _XMLSafetyLimitError(
                f"XML nesting exceeds the {_MAX_XML_DEPTH}-level safety limit"
            )
        if element_count > _MAX_XML_ELEMENTS:
            raise _XMLSafetyLimitError(
                f"XML element count exceeds the {_MAX_XML_ELEMENTS}-element safety limit"
            )

    def end_element(name: str) -> None:
        nonlocal depth
        depth -= 1

    def reject_declaration(*args: object) -> None:
        raise _XMLSafetyLimitError("XML DTD and entity declarations are not accepted")

    def reject_external_entity(*args: object) -> int:
        return 0

    parser.StartElementHandler = start_element
    parser.EndElementHandler = end_element
    parser.StartDoctypeDeclHandler = reject_declaration
    parser.EntityDeclHandler = reject_declaration
    parser.ExternalEntityRefHandler = reject_external_entity
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    parser.Parse(xml_text, True)


def _text(parent: Any, path: str) -> str:
    node = parent.find(path, {"a": ATOM, "arxiv": ARXIV})
    return " ".join("".join(node.itertext()).split()) if node is not None else ""

def _clean_id(raw: str) -> str:
    """Extract an arXiv ID only from a well-formed URL on the exact arxiv.org host."""
    if (not isinstance(raw, str) or not raw or len(raw) > 2_048
            or any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in raw)
            or "\\" in raw or "%" in raw or "?" in raw or "#" in raw):
        return ""
    try:
        parsed = urllib.parse.urlsplit(raw)
        port = parsed.port
    except ValueError:
        return ""
    scheme = parsed.scheme.lower()
    if (scheme not in {"http", "https"}
            or parsed.hostname is None or parsed.hostname.casefold() != "arxiv.org"
            or parsed.username is not None or parsed.password is not None
            or parsed.netloc.endswith(":")
            or parsed.query or parsed.fragment
            or port not in (None, 80 if scheme == "http" else 443)
            or not parsed.path.startswith("/abs/")):
        return ""
    item_id = parsed.path[len("/abs/"):]
    if item_id.endswith("/"):
        item_id = item_id[:-1]
    return item_id if _ARXIV_ID.fullmatch(item_id) else ""


def _base_id(item_id: str) -> str:
    """Remove only a terminal arXiv version suffix, preserving category text."""
    return re.sub(r"v[1-9]\d*\Z", "", item_id)


def _alternate_abs_url(raw_url: str, item_id: str) -> str | None:
    """Accept only HTTPS arXiv abs URLs that identify the same paper."""
    candidate_id = _clean_id(raw_url)
    if not candidate_id:
        return None
    try:
        parsed = urllib.parse.urlsplit(raw_url)
    except ValueError:
        return None
    if parsed.scheme.lower() != "https":
        return None
    if _base_id(candidate_id) != _base_id(item_id):
        return None
    return f"https://arxiv.org/abs/{candidate_id}"

def parse_arxiv_feed(xml_payload: bytes) -> list[ResearchItem]:
    if not isinstance(xml_payload, bytes):
        raise TypeError("arXiv feed payload must be bytes")
    if len(xml_payload) > MAX_RESPONSE_BYTES:
        raise ResearchSourceError("The arXiv response exceeded the 5 MB safety limit")
    try:
        xml_text = xml_payload.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ResearchSourceError("The arXiv feed must use UTF-8 encoding") from exc
    try:
        _preflight_xml_structure(xml_text)
    except _XMLSafetyLimitError as exc:
        raise ResearchSourceError(f"The arXiv XML safety validation failed: {exc}") from exc
    except expat.ExpatError as exc:
        raise ResearchSourceError(f"The arXiv response was not valid XML: {exc}") from exc
    try:
        root = ET.fromstring(
            xml_text,
            forbid_dtd=True,
            forbid_entities=True,
            forbid_external=True,
        )
    except DefusedXmlException as exc:
        raise ResearchSourceError(
            "The arXiv XML contains forbidden DTD or entity declarations"
        ) from exc
    except (ET.ParseError, RecursionError) as exc:
        raise ResearchSourceError(
            f"The arXiv response was not valid XML: {exc}"
        ) from exc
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
        abs_url = f"https://arxiv.org/abs/{_base_id(item_id)}"
        for link in links:
            if link.attrib.get("rel") != "alternate":
                continue
            candidate = _alternate_abs_url(link.attrib.get("href", ""), item_id)
            if candidate is not None:
                abs_url = candidate
                break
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
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ValueError("timeout must be greater than 0 and no more than 180 seconds")
    if isinstance(pause, bool) or not isinstance(pause, (int, float)):
        raise ValueError("pause must be between 0 and 60 seconds")
    try:
        timeout = float(timeout)
        pause = float(pause)
    except (OverflowError, TypeError, ValueError) as exc:
        raise ValueError("timeout or pause is outside its supported numeric range") from exc
    if not math.isfinite(timeout) or timeout <= 0 or timeout > 180:
        raise ValueError("timeout must be greater than 0 and no more than 180 seconds")
    if not math.isfinite(pause) or pause < 0 or pause > 60:
        raise ValueError("pause must be between 0 and 60 seconds")
    if pause:
        time.sleep(pause)
    params = urllib.parse.urlencode({"search_query": query, "start": 0, "max_results": max_results,
                                     "sortBy": "submittedDate", "sortOrder": "descending"})
    request = urllib.request.Request(
        f"https://export.arxiv.org/api/query?{params}",
        headers={"User-Agent": "OPTIC-Research-Monitor/0.6.5 (+https://github.com/Mr-asli/optic; read-only)"},
    )
    try:
        with _open_no_redirect(request, timeout=timeout) as response:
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
