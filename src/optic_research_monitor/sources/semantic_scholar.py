"""Monitor adapter for Semantic Scholar; no Research Agent policy is shared."""
from __future__ import annotations

from optic_research_common import SemanticScholarSource as Provider
from ..models import ResearchItem


class SemanticScholarSource:
    name = "Semantic Scholar"

    def __init__(self, *, api_key: str | None = None) -> None:
        self.api_key = api_key

    def fetch(self, query: str, max_results: int = 30, *, timeout: float = 20.0,
              pause: float = 0.0) -> list[ResearchItem]:
        import time
        if pause:
            if isinstance(pause, bool) or not isinstance(pause, (int, float)) or not 0 <= pause <= 60:
                raise ValueError("pause must be between zero and 60 seconds")
            time.sleep(pause)
        return [ResearchItem(
            id=item.record_id, title=item.title, summary=item.abstract,
            authors=list(item.authors), published=item.published_at or "unknown",
            updated=item.updated_at or item.published_at or "unknown", url=item.url,
            categories=list(item.categories), primary_category=item.categories[0] if item.categories else "",
            source=self.name,
        ) for item in Provider(api_key=self.api_key, timeout=timeout).search(query, limit=max_results)]
