"""Typed data structures and validation for research records."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class ResearchItem:
    """A normalized, source-attributed research record."""

    id: str
    title: str
    summary: str
    authors: list[str]
    published: str
    updated: str
    url: str
    categories: list[str] = field(default_factory=list)
    primary_category: str = ""
    source: str = "arXiv"
    relevance_score: int = 0
    relevance_reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "ResearchItem":
        required = ("id", "title", "summary", "authors", "published", "updated", "url")
        missing = [key for key in required if key not in value]
        if missing:
            raise ValueError(f"Research record is missing required fields: {', '.join(missing)}")
        if not isinstance(value["authors"], list) or not isinstance(value.get("categories", []), list):
            raise ValueError("authors and categories must be arrays")
        return cls(
            id=str(value["id"]),
            title=str(value["title"]),
            summary=str(value["summary"]),
            authors=[str(x) for x in value["authors"]],
            published=str(value["published"]),
            updated=str(value["updated"]),
            url=str(value["url"]),
            categories=[str(x) for x in value.get("categories", [])],
            primary_category=str(value.get("primary_category", "")),
            source=str(value.get("source", "arXiv")),
            relevance_score=max(0, min(100, int(value.get("relevance_score", 0)))),
            relevance_reasons=[str(x) for x in value.get("relevance_reasons", [])],
        )


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
