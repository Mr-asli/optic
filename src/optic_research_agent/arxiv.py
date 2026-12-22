"""Read-only, bounded arXiv Atom source for the standalone research agent."""
from __future__ import annotations

import http.client
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from .models import ResearchItem

_ATOM = "http://www.w3.org/2005/Atom"
_MAX_BYTES = 5_000_000


class ArxivSource:
    name = "arxiv"

    def __init__(self, *, timeout: float = 20.0, max_response_bytes: int = _MAX_BYTES) -> None:
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0 < timeout <= 180:
            raise ValueError("timeout must be between 0 and 180 seconds")
        if isinstance(max_response_bytes, bool) or not isinstance(max_response_bytes, int) or not 1_024 <= max_response_bytes <= _MAX_BYTES:
            raise ValueError("max_response_bytes must be between 1024 and 5 MB")
        self.timeout, self.max_response_bytes = float(timeout), max_response_bytes

    def search(self, query: str, *, limit: int = 20) -> list[ResearchItem]:
        if not isinstance(query, str) or not query.strip() or len(query) > 2_000:
            raise ValueError("query must be non-empty and at most 2000 characters")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 50:
            raise ValueError("limit must be between 1 and 50")
        params = urllib.parse.urlencode({"search_query": query, "start": 0, "max_results": limit,
                                         "sortBy": "submittedDate", "sortOrder": "descending"})
        request = urllib.request.Request("https://export.arxiv.org/api/query?" + params,
            headers={"User-Agent": "OPTIC-Standalone-Research-Agent/1.0 (read-only)"})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = response.read(self.max_response_bytes + 1)
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError) as exc:
            raise RuntimeError("arXiv request failed") from exc
        if len(payload) > self.max_response_bytes:
            raise ValueError("arXiv response exceeds configured byte limit")
        text = payload.decode("utf-8-sig")
        if "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper():
            raise ValueError("XML declarations with DTD/entities are not accepted")
        try:
            root = ET.fromstring(text)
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
            item_id = raw_id.rstrip("/").split("/abs/")[-1]
            abstract = value("summary")
            published = value("published")
            authors = tuple(" ".join("".join(node.itertext()).split()) for node in entry.findall(f"{{{_ATOM}}}author/{{{_ATOM}}}name"))
            results.append(ResearchItem(item_id=item_id, title=title, abstract=abstract,
                url=f"https://arxiv.org/abs/{item_id}", source=self.name, published_at=published,
                authors=authors))
        return results
