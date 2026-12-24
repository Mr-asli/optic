"""Normalized bibliographic records shared by independent research consumers."""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True, slots=True)
class ResearchRecord:
    record_id: str
    title: str
    abstract: str
    authors: tuple[str, ...]
    published_at: str
    updated_at: str
    url: str
    source: str
    categories: tuple[str, ...] = ()
    doi: str = ""

    def __post_init__(self) -> None:
        for name in ("record_id", "title", "url", "source"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > 4_000:
                raise ValueError(f"{name} must be bounded non-empty text")
        if not isinstance(self.abstract, str) or len(self.abstract) > 100_000:
            raise ValueError("abstract must be bounded text")
        for name in ("authors", "categories"):
            values = getattr(self, name)
            if not isinstance(values, (tuple, list)) or len(values) > 200 or any(
                not isinstance(item, str) or len(item) > 1_000 for item in values
            ):
                raise ValueError(f"{name} must be a bounded sequence of text")
            object.__setattr__(self, name, tuple(values))
        for name in ("published_at", "updated_at", "doi"):
            value = getattr(self, name)
            if not isinstance(value, str) or len(value) > 256:
                raise ValueError(f"{name} must be bounded text")
        parts = urlsplit(self.url)
        if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
            raise ValueError("research record URL must be HTTPS without embedded credentials")
