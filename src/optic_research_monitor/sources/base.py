"""Stable protocol for replaceable read-only research metadata sources."""
from typing import Protocol
from ..models import ResearchItem

class ResearchSource(Protocol):
    name: str

    def fetch(self, query: str, max_results: int = 30, *, timeout: float = 20.0,
              pause: float = 0.0) -> list[ResearchItem]:
        """Return normalized metadata; never execute retrieved content."""
        ...
