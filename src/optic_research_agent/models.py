"""Standalone research-agent data contracts; intentionally independent of optic_core."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import math
from typing import Protocol, Sequence


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@dataclass(frozen=True, slots=True)
class ProjectProfile:
    project_id: str
    mission: str
    research_areas: tuple[str, ...]
    current_capabilities: tuple[str, ...] = ()
    open_questions: tuple[str, ...] = ()
    constraints: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.project_id, str) or not self.project_id.strip():
            raise ValueError("project_id is required")
        if not isinstance(self.mission, str) or not self.mission.strip() or len(self.mission) > 10_000:
            raise ValueError("mission must be non-empty and bounded")
        for name in ("research_areas", "current_capabilities", "open_questions", "constraints"):
            values = getattr(self, name)
            if not isinstance(values, (tuple, list)) or any(not isinstance(x, str) or not x.strip() for x in values):
                raise ValueError(f"{name} must contain non-empty strings")
            if len(values) > 100:
                raise ValueError(f"{name} exceeds the item limit")
            object.__setattr__(self, name, tuple(values))


@dataclass(frozen=True, slots=True)
class ResearchItem:
    item_id: str
    title: str
    abstract: str
    url: str
    source: str
    published_at: str = ""
    authors: tuple[str, ...] = ()
    metadata: dict = field(default_factory=dict, repr=False, compare=False)

    def __post_init__(self) -> None:
        for name in ("item_id", "title", "url", "source"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > 4_000:
                raise ValueError(f"{name} must be non-empty bounded text")
        if not isinstance(self.abstract, str) or len(self.abstract) > 100_000:
            raise ValueError("abstract must be bounded text")
        if not isinstance(self.authors, (tuple, list)) or any(not isinstance(x, str) for x in self.authors):
            raise ValueError("authors must be strings")
        if len(self.authors) > 100 or len(self.published_at) > 100:
            raise ValueError("authors or publication date exceed limits")
        if not isinstance(self.metadata, dict):
            raise ValueError("metadata must be a dictionary")
        try:
            if len(json.dumps(self.metadata, ensure_ascii=False, allow_nan=False)) > 64_000:
                raise ValueError("metadata exceeds 64 KB")
        except (TypeError, ValueError, RecursionError) as exc:
            raise ValueError("metadata must be bounded finite JSON data") from exc
        object.__setattr__(self, "authors", tuple(self.authors))


@dataclass(frozen=True, slots=True)
class Assessment:
    item: ResearchItem
    relevance: float
    matched_topics: tuple[str, ...]
    summary: str
    potential_impact: str
    risks: tuple[str, ...] = ()
    suggested_experiments: tuple[str, ...] = ()
    confidence: float = 0.0
    status: str = "candidate"
    created_at: str = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        for name, value in (("relevance", self.relevance), ("confidence", self.confidence)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f"{name} must be finite and between zero and one")
        if not isinstance(self.summary, str) or len(self.summary) > 10_000:
            raise ValueError("assessment summary must be bounded text")
        if not isinstance(self.potential_impact, str) or len(self.potential_impact) > 4_000:
            raise ValueError("potential impact must be bounded text")
        for name in ("matched_topics", "risks", "suggested_experiments"):
            values = getattr(self, name)
            if not isinstance(values, (tuple, list)) or len(values) > 100 or any(not isinstance(x, str) or len(x) > 2_000 for x in values):
                raise ValueError(f"{name} must be a bounded sequence of strings")
            object.__setattr__(self, name, tuple(values))
        if self.status not in {"candidate", "reviewed", "accepted", "rejected", "deferred"}:
            raise ValueError("invalid assessment status")


class ResearchSource(Protocol):
    name: str
    def search(self, query: str, *, limit: int = 20) -> Sequence[ResearchItem]: ...


class ResearchAnalyst(Protocol):
    """Optional independent reasoning backend; return a bounded Assessment for one item."""
    def assess(self, profile: ProjectProfile, item: ResearchItem) -> Assessment: ...
