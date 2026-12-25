"""Independent evidence-to-recommendation research workflow."""
from __future__ import annotations

import re
from dataclasses import replace
from typing import Sequence

from .models import Assessment, ProjectProfile, ResearchAnalyst, ResearchItem, ResearchSource, json_value
from .store import ResearchStore
from .urls import canonical_url

_WORD = re.compile(r"[\w'-]{3,}", re.UNICODE)


def _terms(value: str) -> set[str]:
    return set(_WORD.findall(value.casefold()))


class ResearchAgent:
    """Research loop: collect, deduplicate, assess, persist, and await human review.

    It cannot modify project source code, execute tools, or silently accept recommendations.
    Sources and optional analyst are injected; no OPTIC runtime dependency exists.
    """
    def __init__(self, profile: ProjectProfile, sources: Sequence[ResearchSource], store: ResearchStore,
                 analyst: ResearchAnalyst | None = None, *, max_sources: int = 20,
                 max_items_per_source: int = 50, min_relevance: float = 0.05) -> None:
        if not isinstance(profile, ProjectProfile) or not isinstance(store, ResearchStore):
            raise TypeError("profile and store have invalid types")
        if isinstance(max_sources, bool) or not isinstance(max_sources, int) or not 1 <= max_sources <= 100:
            raise ValueError("max_sources must be between 1 and 100")
        if not isinstance(sources, (tuple, list)) or len(sources) > max_sources or any(not callable(getattr(s, "search", None)) for s in sources):
            raise ValueError("sources must be a bounded list of search providers")
        if analyst is not None and not callable(getattr(analyst, "assess", None)):
            raise ValueError("analyst must implement assess(profile, item)")
        if isinstance(max_items_per_source, bool) or not isinstance(max_items_per_source, int) or not 1 <= max_items_per_source <= 100:
            raise ValueError("max_items_per_source must be between 1 and 100")
        if isinstance(min_relevance, bool) or not isinstance(min_relevance, (int, float)) or not 0 <= min_relevance <= 1:
            raise ValueError("min_relevance must be between zero and one")
        self.profile, self.sources, self.store, self.analyst = profile, tuple(sources), store, analyst
        self.max_items_per_source, self.min_relevance = max_items_per_source, float(min_relevance)

    def _baseline_assessment(self, item: ResearchItem) -> Assessment:
        project_terms = _terms(" ".join((self.profile.mission, *self.profile.research_areas,
            *self.profile.current_capabilities, *self.profile.open_questions)))
        item_terms = _terms(item.title + " " + item.abstract)
        matched = tuple(sorted(project_terms & item_terms))
        coverage = len(matched) / max(1, min(len(project_terms), 30))
        relevance = min(1.0, coverage * 3.0)
        return Assessment(item=item, relevance=relevance, matched_topics=matched,
            summary=(item.abstract[:1_000] if item.abstract else "No abstract supplied; inspect the source."),
            potential_impact=("Potentially relevant; technical validation required." if relevance >= 0.2 else "Weak lexical overlap; manual relevance review required."),
            risks=("Keyword overlap is not semantic understanding.", "Claims and experimental results have not been independently verified."),
            suggested_experiments=("Extract the paper's core claim and reproduce its stated baseline.",
                "Compare against the current project baseline before adopting the method."),
            confidence=0.2, status="candidate")

    def plan_queries(self, *, max_queries: int = 10) -> tuple[str, ...]:
        """Create a transparent research agenda from open questions and declared areas."""
        if isinstance(max_queries, bool) or not isinstance(max_queries, int) or not 1 <= max_queries <= 50:
            raise ValueError("max_queries must be between 1 and 50")
        candidates = [*self.profile.open_questions, *self.profile.research_areas]
        if not candidates:
            candidates = [self.profile.mission]
        unique = tuple(dict.fromkeys(" ".join(item.split()) for item in candidates if item.strip()))
        return unique[:max_queries]

    def run_cycle(self, *, max_queries: int = 10) -> list[Assessment]:
        """Run one bounded evidence-gathering cycle over the project's research agenda."""
        gathered: dict[str, Assessment] = {}
        for query in self.plan_queries(max_queries=max_queries):
            for assessment in self.run(query):
                key = canonical_url(assessment.item.url)
                previous = gathered.get(key)
                if previous is None or assessment.relevance > previous.relevance:
                    gathered[key] = assessment
        results = list(gathered.values())
        results.sort(key=lambda x: (-x.relevance, x.item.item_id))
        return results

    def run(self, query: str) -> list[Assessment]:
        if not isinstance(query, str) or not query.strip() or len(query) > 2_000:
            raise ValueError("query must be non-empty and at most 2000 characters")
        gathered: dict[str, ResearchItem] = {}
        id_to_url: dict[str, str] = {}
        for source in self.sources:
            items = source.search(query, limit=self.max_items_per_source)
            if not isinstance(items, Sequence):
                raise TypeError("research sources must return a bounded sequence")
            if len(items) > self.max_items_per_source:
                raise ValueError(f"source {getattr(source, 'name', 'unknown')} exceeded its result limit")
            for item in items:
                if not isinstance(item, ResearchItem):
                    raise TypeError("research sources must return ResearchItem instances")
                canonical = canonical_url(item.url)
                prior_url = id_to_url.get(item.item_id)
                if prior_url is not None and prior_url != canonical:
                    raise ValueError("one research item ID refers to conflicting canonical URLs")
                id_to_url[item.item_id] = canonical
                gathered.setdefault(canonical, item)
        assessments = []
        for item in gathered.values():
            assessment = self.analyst.assess(self.profile, item) if self.analyst else self._baseline_assessment(item)
            if not isinstance(assessment, Assessment) or not isinstance(assessment.item, ResearchItem):
                raise ValueError("analyst returned an invalid or mismatched assessment")
            assessed_item = assessment.item
            try:
                same_canonical_url = canonical_url(assessed_item.url) == canonical_url(item.url)
            except ValueError as exc:
                raise ValueError("analyst returned an invalid or mismatched assessment") from exc
            same_evidence = (
                assessed_item.item_id == item.item_id
                and assessed_item.source == item.source
                and same_canonical_url
                and assessed_item.title == item.title
                and assessed_item.abstract == item.abstract
                and assessed_item.published_at == item.published_at
                and assessed_item.authors == item.authors
                and json_value(assessed_item.metadata) == json_value(item.metadata)
            )
            if not same_evidence:
                raise ValueError("analyst returned an invalid or mismatched assessment or modified source evidence")
            # Keep the canonical source-owned evidence object; the analyst supplies
            # assessment fields only, never an alternate serialization of the item.
            assessment = replace(assessment, item=item)
            if assessment.relevance >= self.min_relevance:
                self.store.upsert(replace(assessment, status="candidate"))
                assessments.append(replace(assessment, status="candidate"))
        assessments.sort(key=lambda x: (-x.relevance, x.item.item_id))
        return assessments
