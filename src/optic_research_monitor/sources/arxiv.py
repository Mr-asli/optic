"""arXiv implementation of the ResearchSource protocol."""
from ..arxiv import fetch_arxiv
from ..models import ResearchItem

class ArxivSource:
    name = "arXiv"

    def fetch(self, query: str, max_results: int = 30, *, timeout: float = 20.0,
              pause: float = 0.0) -> list[ResearchItem]:
        return fetch_arxiv(query, max_results, timeout=timeout, pause=pause)
