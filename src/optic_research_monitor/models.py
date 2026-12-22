"""Validated, source-attributed research record contracts."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlsplit


@dataclass(slots=True)
class ResearchItem:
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

    def __post_init__(self) -> None:
        for name in ("id", "title", "url", "source"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"research field {name!r} must be non-empty text")
        if not isinstance(self.summary, str):
            raise ValueError("summary must be text")
        if not isinstance(self.published, str) or not isinstance(self.updated, str):
            raise ValueError("published and updated timestamps must be text")
        if not isinstance(self.authors, list) or not all(isinstance(x, str) for x in self.authors):
            raise ValueError("authors must be an array of strings")
        if not isinstance(self.categories, list) or not all(isinstance(x, str) for x in self.categories):
            raise ValueError("categories must be an array of strings")
        if not isinstance(self.relevance_reasons, list) or not all(isinstance(x, str) for x in self.relevance_reasons):
            raise ValueError("relevance_reasons must be an array of strings")
        if isinstance(self.relevance_score, bool) or not isinstance(self.relevance_score, int) or not 0 <= self.relevance_score <= 100:
            raise ValueError("relevance_score must be an integer between 0 and 100")
        if any(character.isspace() or ord(character) < 32 or ord(character) == 127 for character in self.url):
            raise ValueError("research URL must not contain whitespace or control characters")
        parsed = urlsplit(self.url)
        if parsed.scheme not in {"https", "http"} or not parsed.netloc or parsed.username is not None or parsed.password is not None:
            raise ValueError("research URL must use http or https and include a host")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "ResearchItem":
        if not isinstance(value, dict):
            raise ValueError("each research record must be an object")
        required = ("id", "title", "summary", "authors", "published", "updated", "url")
        missing = [key for key in required if key not in value]
        if missing:
            raise ValueError(f"Research record is missing required fields: {', '.join(missing)}")
        allowed = {"id", "title", "summary", "authors", "published", "updated", "url",
                   "categories", "primary_category", "source", "relevance_score", "relevance_reasons"}
        return cls(**{key: value[key] for key in allowed if key in value})


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
