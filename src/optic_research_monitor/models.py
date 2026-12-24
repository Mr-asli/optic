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
        limits = {"id": 512, "title": 10_000, "url": 2_048, "source": 256}
        for name, limit in limits.items():
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > limit:
                raise ValueError(f"research field {name!r} must be non-empty text of at most {limit} characters")
        if not isinstance(self.summary, str) or len(self.summary) > 100_000:
            raise ValueError("summary must be text of at most 100000 characters")
        if (not isinstance(self.published, str) or len(self.published) > 100
                or not isinstance(self.updated, str) or len(self.updated) > 100):
            raise ValueError("published and updated timestamps must be bounded text")
        for name, values, maximum, item_limit in (
            ("authors", self.authors, 100, 1_000),
            ("categories", self.categories, 100, 256),
            ("relevance_reasons", self.relevance_reasons, 100, 2_000),
        ):
            if (not isinstance(values, list) or len(values) > maximum
                    or any(not isinstance(value, str) or len(value) > item_limit for value in values)):
                raise ValueError(f"{name} must be a bounded array of strings")
        if not isinstance(self.primary_category, str) or len(self.primary_category) > 256:
            raise ValueError("primary_category must be bounded text")
        # Detach from caller-owned lists; the model remains deliberately mutable for
        # the Monitor's explicit relevance-scoring step.
        self.authors = list(self.authors)
        self.categories = list(self.categories)
        self.relevance_reasons = list(self.relevance_reasons)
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
