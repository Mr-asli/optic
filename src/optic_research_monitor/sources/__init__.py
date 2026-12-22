"""Pluggable public research-source adapters."""
from .base import ResearchSource
from .arxiv import ArxivSource
from .crossref import CrossrefSource

__all__ = ["ResearchSource", "ArxivSource", "CrossrefSource"]
