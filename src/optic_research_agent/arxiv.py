"""Read-only, bounded arXiv Atom source for the standalone research agent."""
from __future__ import annotations

import http.client
import re
import threading
from time import monotonic, sleep
import urllib.error
import urllib.parse
import urllib.request
from xml.parsers import expat

from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException
from .models import ResearchItem

_ATOM = "http://www.w3.org/2005/Atom"
_MAX_BYTES = 5_000_000
_MAX_XML_DEPTH = 64
_MAX_XML_ELEMENTS = 50_000
_ARXIV_FIELD = re.compile(r"\b(?:all|ti|au|abs|co|jr|cat|rn|id|doi|report)\s*:", re.IGNORECASE)
_ARXIV_OPERATOR = re.compile(r"\b(?:AND|OR|ANDNOT)\b")
_ARXIV_ID = re.compile(
    r"(?:[0-9]{2}(?:0[1-9]|1[0-2])\.[0-9]{4,5}|"
    r"[A-Za-z][A-Za-z0-9]*(?:[.-][A-Za-z0-9]+)*/[0-9]{7})(?:v[1-9][0-9]*)?\Z"
)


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


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Reject redirects from the fixed arXiv API endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl) -> None:
        return None


def _open_no_redirect(request: urllib.request.Request, timeout: float):
    """Open an arXiv request without following any HTTP redirect."""
    opener = urllib.request.build_opener(_NoRedirect)
    return opener.open(request, timeout=timeout)


def _arxiv_id_from_url(raw_url: str) -> str | None:
    """Return a syntactically valid arXiv ID from an exact arxiv.org abs URL."""
    if (not isinstance(raw_url, str) or not raw_url or len(raw_url) > 2_048
            or any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in raw_url)
            or "\\" in raw_url or "%" in raw_url or "?" in raw_url or "#" in raw_url):
        return None
    try:
        parsed = urllib.parse.urlsplit(raw_url)
        port = parsed.port
    except ValueError:
        return None
    scheme = parsed.scheme.lower()
    if (scheme not in {"http", "https"}
            or parsed.hostname is None or parsed.hostname.casefold() != "arxiv.org"
            or parsed.username is not None or parsed.password is not None
            or parsed.netloc.endswith(":")
            or parsed.query or parsed.fragment
            or port not in (None, 80 if scheme == "http" else 443)):
        return None
    if not parsed.path.startswith("/abs/"):
        return None
    item_id = parsed.path[len("/abs/"):]
    if item_id.endswith("/"):
        item_id = item_id[:-1]
    if not _ARXIV_ID.fullmatch(item_id):
        return None
    return item_id


def _normalize_search_query(query: str) -> str:
    """Treat natural-language CLI/profile questions as literal all-field phrases.

    Explicit arXiv field/boolean expressions remain untouched so advanced users
    retain the API's native query language. This is query normalization only;
    it does not rewrite, interpret, or assess retrieved research content.
    """
    normalized = " ".join(query.split())
    if _ARXIV_FIELD.search(normalized) or _ARXIV_OPERATOR.search(normalized):
        return normalized
    escaped = normalized.replace("\\", "\\\\").replace('"', r'\"')
    return f'all:"{escaped}"'


class ArxivSource:
    name = "arxiv"
    # arXiv's public API policy asks clients to wait at least three seconds
    # between requests and avoid concurrent API connections. The process-local
    # lock also coordinates multiple source instances in one Python process.
    _min_request_interval = 3.0
    _request_lock = threading.Lock()
    _last_request_finished: float | None = None

    def __init__(self, *, timeout: float = 20.0, max_response_bytes: int = _MAX_BYTES) -> None:
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
            raise ValueError("timeout must be between 0 and 180 seconds")
        try:
            timeout_value = float(timeout)
        except (OverflowError, TypeError, ValueError) as exc:
            raise ValueError("timeout must be between 0 and 180 seconds") from exc
        if not 0 < timeout_value <= 180:
            raise ValueError("timeout must be between 0 and 180 seconds")
        if isinstance(max_response_bytes, bool) or not isinstance(max_response_bytes, int) or not 1_024 <= max_response_bytes <= _MAX_BYTES:
            raise ValueError("max_response_bytes must be between 1024 and 5 MB")
        self.timeout, self.max_response_bytes = timeout_value, max_response_bytes

    def search(self, query: str, *, limit: int = 20) -> list[ResearchItem]:
        if not isinstance(query, str) or not query.strip() or len(query) > 2_000:
            raise ValueError("query must be non-empty and at most 2000 characters")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 50:
            raise ValueError("limit must be between 1 and 50")
        normalized_query = _normalize_search_query(query)
        params = urllib.parse.urlencode({"search_query": normalized_query, "start": 0, "max_results": limit,
                                         "sortBy": "submittedDate", "sortOrder": "descending"})
        request = urllib.request.Request("https://export.arxiv.org/api/query?" + params,
            headers={"User-Agent": "OPTIC-Research-Agent/0.6.5 (read-only)"})
        # Serialize requests from all ArxivSource instances in this process.
        # The interval is measured from completion, a conservative policy that
        # avoids bursts even when a previous request took substantial time.
        try:
            with type(self)._request_lock:
                previous = type(self)._last_request_finished
                if previous is not None:
                    remaining = type(self)._min_request_interval - (monotonic() - previous)
                    if remaining > 0:
                        sleep(remaining)
                try:
                    with _open_no_redirect(request, timeout=self.timeout) as response:
                        payload = response.read(self.max_response_bytes + 1)
                finally:
                    type(self)._last_request_finished = monotonic()
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError) as exc:
            raise RuntimeError("arXiv request failed") from exc
        if len(payload) > self.max_response_bytes:
            raise ValueError("arXiv response exceeds configured byte limit")
        try:
            text = payload.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("arXiv returned a non-UTF-8 response") from exc
        try:
            _preflight_xml_structure(text)
        except _XMLSafetyLimitError as exc:
            raise ValueError(f"arXiv XML safety validation failed: {exc}") from exc
        except expat.ExpatError as exc:
            raise ValueError("arXiv returned malformed XML") from exc
        try:
            root = ET.fromstring(
                text,
                forbid_dtd=True,
                forbid_entities=True,
                forbid_external=True,
            )
        except DefusedXmlException as exc:
            raise ValueError(
                "arXiv XML contains forbidden DTD or entity declarations"
            ) from exc
        except (ET.ParseError, RecursionError) as exc:
            raise ValueError("arXiv returned malformed XML") from exc
        if root.tag != f"{{{_ATOM}}}feed":
            raise ValueError("response is not an Atom feed")
        entries = root.findall(f"{{{_ATOM}}}entry")
        if len(entries) > limit:
            raise ValueError("arXiv returned more entries than requested")
        results = []
        for entry in entries:
            def value(tag: str) -> str:
                node = entry.find(f"{{{_ATOM}}}{tag}")
                return " ".join("".join(node.itertext()).split()) if node is not None else ""
            raw_id, title = value("id"), value("title")
            if not raw_id or not title:
                continue
            item_id = _arxiv_id_from_url(raw_id)
            if item_id is None:
                continue
            abstract = value("summary")
            published = value("published")
            authors = tuple(" ".join("".join(node.itertext()).split()) for node in entry.findall(f"{{{_ATOM}}}author/{{{_ATOM}}}name"))
            results.append(ResearchItem(item_id=item_id, title=title, abstract=abstract,
                url=f"https://arxiv.org/abs/{item_id}", source=self.name, published_at=published,
                authors=authors))
        return results
