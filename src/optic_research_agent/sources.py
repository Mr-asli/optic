"""Research Agent adapters for shared read-only bibliographic providers."""
from __future__ import annotations

from typing import Sequence
from optic_research_common import CrossrefSource as CommonCrossref
from optic_research_common import OpenAlexSource as CommonOpenAlex
from optic_research_common import SemanticScholarSource as CommonSemanticScholar
from .models import ResearchItem


class _AgentSource:
    provider = None
    name = "Research source"

    def search(self, query: str, *, limit: int = 20) -> Sequence[ResearchItem]:
        if self.provider is None:
            raise RuntimeError("research provider is not configured")
        return [ResearchItem(
            item_id=record.record_id, title=record.title, abstract=record.abstract,
            url=record.url, source=record.source, published_at=record.published_at,
            authors=record.authors, metadata={"categories": list(record.categories), "doi": record.doi,
                                              "updated_at": record.updated_at},
        ) for record in self.provider.search(query, limit=limit)]


class CrossrefResearchSource(_AgentSource):
    name = "Crossref"
    def __init__(self, *, mailto: str | None = None, timeout: float = 20.0) -> None:
        self.provider = CommonCrossref(mailto=mailto, timeout=timeout)


class OpenAlexResearchSource(_AgentSource):
    name = "OpenAlex"
    def __init__(self, *, api_key: str | None = None, mailto: str | None = None,
                 timeout: float = 20.0) -> None:
        self.provider = CommonOpenAlex(api_key=api_key, mailto=mailto, timeout=timeout)


class SemanticScholarResearchSource(_AgentSource):
    name = "Semantic Scholar"
    def __init__(self, *, api_key: str | None = None, timeout: float = 20.0) -> None:
        self.provider = CommonSemanticScholar(api_key=api_key, timeout=timeout)
