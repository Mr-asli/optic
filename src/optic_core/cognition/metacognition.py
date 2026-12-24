"""Explicit heuristic assessments of evidence coverage and uncertainty."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable
from .world_model import WorldFact, FactStatus


@dataclass(frozen=True, slots=True)
class ConfidenceAssessment:
    evidence_count: int
    independent_source_count: int
    contradiction_count: int
    coverage_score: float
    uncertainty_score: float
    method: str = "transparent_heuristic_v1"


def assess_confidence(facts: Iterable[WorldFact]) -> ConfidenceAssessment:
    items = tuple(facts)
    if len(items) > 100_000 or any(not isinstance(item, WorldFact) for item in items):
        raise ValueError("facts must be a bounded sequence of WorldFact records")
    sources = {source for item in items for source in item.source_ids}
    contradictions = sum(item.status == FactStatus.CONFLICTED for item in items)
    independent = len(sources)
    coverage = min(1.0, 0.25 * len(items) + 0.1 * independent)
    conflict_penalty = min(1.0, contradictions / max(1, len(items)))
    source_bonus = min(0.5, max(0, independent - 1) * 0.1)
    uncertainty = max(0.0, min(1.0, 1.0 - coverage + conflict_penalty * 0.5 - source_bonus))
    return ConfidenceAssessment(len(items), independent, contradictions, coverage, uncertainty)
