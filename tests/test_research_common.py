from __future__ import annotations

import optic_research_common.sources as source_module

import pytest

from optic_research_common import CrossrefSource, OpenAlexSource, SemanticScholarSource
from optic_research_common.http import ResearchHTTPError
from optic_research_agent.sources import OpenAlexResearchSource
from optic_research_monitor.sources.openalex import OpenAlexSource as MonitorOpenAlexSource


def test_openalex_normalizes_records(monkeypatch):
    monkeypatch.setattr(source_module, "get_json", lambda *a, **k: {
        "results": [{
            "id": "https://openalex.org/W1", "title": "A paper", "publication_date": "2026-03-04",
            "abstract_inverted_index": {"Evidence": [0], "matters.": [1]},
            "authorships": [{"author": {"display_name": "A Researcher"}}],
            "primary_location": {"landing_page_url": "https://example.org/paper"},
            "topics": [{"display_name": "Cognition"}], "doi": "https://doi.org/10.1/2",
        }]
    })
    records = OpenAlexSource().search("cognition", limit=10)
    assert records[0].abstract == "Evidence matters."
    assert records[0].authors == ("A Researcher",)
    assert records[0].source == "OpenAlex"


def test_semantic_scholar_normalizes_paper(monkeypatch):
    monkeypatch.setattr(source_module, "get_json", lambda *a, **k: {
        "data": [{"paperId": "paper-1", "title": "A study", "abstract": "A bounded abstract.",
                  "year": 2024, "publicationDate": "2024-06-02",
                  "authors": [{"name": "Researcher"}], "url": "https://www.semanticscholar.org/paper/paper-1",
                  "externalIds": {"DOI": "10.1/abc"}, "fieldsOfStudy": ["Physics"]}]
    })
    record = SemanticScholarSource().search("study")[0]
    assert record.published_at == "2024-06-02"
    assert record.authors == ("Researcher",)
    assert record.doi == "10.1/abc"


def test_crossref_normalizes_works(monkeypatch):
    monkeypatch.setattr(source_module, "get_json", lambda *a, **k: {
        "message": {"items": [{"DOI": "10.1000/test", "title": ["A result"],
            "author": [{"given": "Ada", "family": "Lovelace"}],
            "published": {"date-parts": [[2025, 2, 3]]}, "abstract": "<jats:p>Useful.</jats:p>",
            "subject": ["Mathematics"]}]}
    })
    record = CrossrefSource().search("mathematics")[0]
    assert record.published_at == "2025-02-03"
    assert record.abstract == "Useful."
    assert record.url == "https://doi.org/10.1000/test"


def test_provider_error_is_not_swallowed(monkeypatch):
    def fail(*args, **kwargs):
        raise ResearchHTTPError("rate limit")
    monkeypatch.setattr(source_module, "get_json", fail)
    with pytest.raises(ResearchHTTPError, match="rate limit"):
        OpenAlexSource().search("cognition")


def test_shared_source_adapters_map_into_separate_consumers(monkeypatch):
    def fake_search(self, query, *, limit):
        from optic_research_common.models import ResearchRecord
        return [ResearchRecord("id", "Title", "Abstract", ("Author",), "2026-01-01", "2026-01-01",
                               "https://example.org/item", "OpenAlex")]
    monkeypatch.setattr(source_module.OpenAlexSource, "search", fake_search)
    agent_record = OpenAlexResearchSource().search("query")[0]
    monitor_record = MonitorOpenAlexSource().fetch("query")[0]
    assert agent_record.item_id == monitor_record.id == "id"
    assert agent_record.source == monitor_record.source == "OpenAlex"
    assert agent_record is not monitor_record


def test_shared_http_transport_rejects_non_allowlisted_hosts_before_network():
    with pytest.raises(ValueError, match="approved public metadata hosts"):
        source_module.get_json("https://example.com/collect")
