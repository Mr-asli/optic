from __future__ import annotations

from unittest.mock import patch
import pytest

from optic_research_common.models import ResearchRecord


def _record():
    return ResearchRecord(record_id="W1", title="Paper", abstract="Abstract", authors=("A",),
                          published_at="2026-01-01", updated_at="2026-01-02", url="https://example.org/paper",
                          source="provider", categories=("AI",), doi="10/abc")


def test_monitor_crossref_adapter_parses_and_maps_records():
    from optic_research_monitor.sources.crossref import CrossrefSource, parse_crossref_payload
    payload = b'{"message":{"items":[{"DOI":"10/abc","title":["Paper"],"URL":"https://doi.org/10/abc"}]}}'
    records = parse_crossref_payload(payload)
    assert records[0].id == "10/abc"
    with patch("optic_research_monitor.sources.crossref.Provider.search", return_value=[_record()]) as search:
        result = CrossrefSource().fetch("memory", 5, timeout=2)
    assert result[0].source == "Crossref" and result[0].primary_category == "AI"
    search.assert_called_once_with("memory", limit=5)
    with pytest.raises(ValueError):
        CrossrefSource().fetch("memory", pause=True)


def test_monitor_openalex_adapter_maps_provider_and_pause(monkeypatch):
    from optic_research_monitor.sources.openalex import OpenAlexSource
    with patch("optic_research_monitor.sources.openalex.Provider.search", return_value=[_record()]) as search:
        result = OpenAlexSource(api_key="key", mailto="a@b").fetch("query", 3, timeout=4)
    assert result[0].id == "W1" and result[0].source == "OpenAlex"
    search.assert_called_once_with("query", limit=3)
    with pytest.raises(ValueError):
        OpenAlexSource().fetch("query", pause=True)


def test_monitor_semantic_scholar_adapter_maps_provider(monkeypatch):
    from optic_research_monitor.sources.semantic_scholar import SemanticScholarSource
    with patch("optic_research_monitor.sources.semantic_scholar.Provider.search", return_value=[_record()]) as search:
        result = SemanticScholarSource(api_key="key").fetch("query", 2, timeout=3)
    assert result[0].source == "Semantic Scholar"
    search.assert_called_once_with("query", limit=2)
    with pytest.raises(ValueError):
        SemanticScholarSource().fetch("query", pause=-1)


def test_monitor_arxiv_wrapper_delegates_arguments(monkeypatch):
    from optic_research_monitor.sources.arxiv import ArxivSource
    with patch("optic_research_monitor.sources.arxiv.fetch_arxiv", return_value=[_record()]) as fetch:
        result = ArxivSource().fetch("all:memory", 4, timeout=3, pause=1)
    assert result[0].record_id == "W1"
    fetch.assert_called_once_with("all:memory", 4, timeout=3, pause=1)
