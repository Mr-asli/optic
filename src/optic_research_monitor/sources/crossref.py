"""Research Monitor adapter for the shared read-only Crossref transport."""
from __future__ import annotations

from optic_research_common import CrossrefSource as Provider
from optic_research_common import parse_crossref_payload as _parse
from optic_research_monitor.errors import ResearchSourceError
from ..models import ResearchItem


def parse_crossref_payload(payload: bytes) -> list[ResearchItem]:
    try:
        records = _parse(payload, limit=100)
    except (ValueError, RuntimeError, TypeError) as exc:
        raise ResearchSourceError("Crossref returned an invalid response") from exc
    return [ResearchItem(
        id=item.doi, title=item.title, summary=item.abstract,
        authors=list(item.authors), published=item.published_at or "unknown",
        updated=item.updated_at or item.published_at or "unknown", url=item.url,
        categories=list(item.categories), primary_category=item.categories[0] if item.categories else "",
        source="Crossref",
    ) for item in records]


class CrossrefSource:
    name = "Crossref"

    def fetch(self, query: str, max_results: int = 30, *, timeout: float = 20.0,
              pause: float = 0.0) -> list[ResearchItem]:
        import time
        if isinstance(pause, bool) or not isinstance(pause, (int, float)) or not 0 <= pause <= 60:
            raise ValueError("pause must be between zero and 60 seconds")
        if pause:
            time.sleep(pause)
        records = Provider(timeout=timeout).search(query, limit=max_results)
        return [ResearchItem(
            id=item.doi, title=item.title, summary=item.abstract,
            authors=list(item.authors), published=item.published_at or "unknown",
            updated=item.updated_at or item.published_at or "unknown", url=item.url,
            categories=list(item.categories), primary_category=item.categories[0] if item.categories else "",
            source=self.name,
        ) for item in records]
