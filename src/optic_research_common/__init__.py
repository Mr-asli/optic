"""Shared, read-only transport and normalized records for external research sources.

This package contains source-level infrastructure only. It does not own either
Research Agent or Research Monitor workflow, persistence, scheduling, or policy.
"""
from .models import ResearchRecord
from .sources import CrossrefSource, OpenAlexSource, SemanticScholarSource, parse_crossref_payload

__all__ = ["ResearchRecord", "CrossrefSource", "OpenAlexSource", "SemanticScholarSource", "parse_crossref_payload"]

__version__ = "0.6.5"
