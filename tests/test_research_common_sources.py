from __future__ import annotations

import pytest
from unittest.mock import patch

from optic_research_common.sources import (
    OpenAlexSource, SemanticScholarSource, parse_crossref_payload,
    _abstract_from_inverted_index, _date,
)
from optic_research_common.http import ResearchHTTPError


def test_openalex_source_normalizes_and_filters_records():
    payload = {"results": [
        None,
        {"id": "https://openalex.org/W1", "title": "Paper", "publication_date": "2026-02-01",
         "abstract_inverted_index": {"hello": [1], "world": [0]},
         "authorships": [{"author": {"display_name": "A"}}, {}, {"author": {"display_name": ""}}],
         "primary_location": {"landing_page_url": "https://example.org/paper"},
         "topics": [{"display_name": "AI"}, {}], "doi": "https://doi.org/10/x"},
        {"id": "https://openalex.org/W1", "title": "Duplicate"},
        {"id": "bad", "title": "Unsafe", "primary_location": {"landing_page_url": "http://unsafe"}},
        {"id": "https://openalex.org/W2", "display_name": "Fallback title", "doi": "https://doi.org/10/y"},
    ]}
    with patch("optic_research_common.sources.get_json", return_value=payload) as fetch:
        results = OpenAlexSource(api_key=" secret ", mailto=" a@b.test ").search(" memory ", limit=10)
    assert len(results) == 2
    assert results[0].abstract == "world hello"
    assert results[0].authors == ("A",)
    assert results[1].title == "Fallback title"
    assert fetch.call_args.kwargs["headers"] == {"Authorization": "Bearer secret"}


def test_openalex_source_rejects_bad_query_and_response_shape():
    with pytest.raises(ValueError):
        OpenAlexSource().search(" ")
    with patch("optic_research_common.sources.get_json", return_value={}):
        with pytest.raises(ResearchHTTPError, match="results array"):
            OpenAlexSource().search("query")
    assert _abstract_from_inverted_index("bad") == ""
    assert _abstract_from_inverted_index({"word": [True, -1, 100_000]}) == ""
    assert _date("not-a-date") == ""
    assert _date(None) == ""


def test_semantic_scholar_source_maps_records_and_fallbacks():
    payload = {"data": [None,
        {"paperId": "p1", "title": "Paper", "abstract": "Abstract", "year": 2024,
         "authors": [{"name": "A"}, {}, {"name": "B"}], "url": "javascript:alert(1)",
         "externalIds": {"DOI": "10/abc"}, "fieldsOfStudy": ["AI", 1]},
        {"paperId": "p1", "title": "Duplicate"},
        {"paperId": "p2", "title": "Second", "publicationDate": "2025-03-04", "url": "https://example.org"},
    ]}
    with patch("optic_research_common.sources.get_json", return_value=payload) as fetch:
        records = SemanticScholarSource(api_key="key").search("reasoning", limit=10)
    assert len(records) == 2
    assert records[0].published_at == "2024"
    assert records[0].url.startswith("https://www.semanticscholar.org/")
    assert records[0].authors == ("A", "B")
    assert fetch.call_args.kwargs["headers"] == {"x-api-key": "key"}


def test_semantic_scholar_rejects_missing_data_array():
    with patch("optic_research_common.sources.get_json", return_value={}):
        with pytest.raises(ResearchHTTPError, match="data array"):
            SemanticScholarSource().search("query")


def test_crossref_parser_accepts_supported_payload_shapes_and_skips_bad_entries():
    payload = {"message": {"items": [None,
        {"DOI": "10/abc", "title": ["A &amp; B"], "author": [{"given": "A", "family": "B"}],
         "published": {"date-parts": [[2024, 2, 3]]}, "URL": "https://doi.org/10/abc"},
        {"DOI": "10/abc", "title": ["Duplicate"]},
        {"DOI": "10/def", "title": ["Second"], "published": {"date-parts": [[2023]]}},
    ]}}
    records = parse_crossref_payload(payload, limit=10)
    assert len(records) == 2
    assert records[0].published_at == "2024-02-03"
    assert records[0].authors == ("A B",)
    assert records[1].published_at == "2023-01-01"
    assert parse_crossref_payload(b'{"message":{"items":[]}}') == []
    assert parse_crossref_payload('{"message":{"items":[]}}') == []


def test_crossref_parser_rejects_invalid_json_and_shape():
    for payload in (b"\xff", "{bad", [], {}):
        with pytest.raises(ResearchHTTPError):
            parse_crossref_payload(payload)
    with pytest.raises(ValueError):
        parse_crossref_payload({"message": {"items": []}}, limit=101)
