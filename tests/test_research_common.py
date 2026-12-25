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


def test_shared_http_transport_rejects_nonstandard_ports_and_malformed_authority():
    from optic_research_common.http import get_json

    with pytest.raises(ValueError, match="port 443"):
        get_json("https://api.openalex.org:8443/works")
    with pytest.raises(ValueError, match="invalid authority or port"):
        get_json("https://api.openalex.org:not-a-port/works")


def test_shared_http_transport_bounds_and_restricts_caller_headers():
    from optic_research_common.http import get_json

    with pytest.raises(ValueError, match="unsafe, or oversized"):
        get_json("https://api.openalex.org/works", headers={"Host": "127.0.0.1"})
    with pytest.raises(ValueError, match="unsafe, or oversized"):
        get_json("https://api.openalex.org/works", headers={"x-api-key": "x" * 2_049})
    with pytest.raises(ValueError, match="at most 16"):
        get_json("https://api.openalex.org/works", headers={f"x-{i}": "v" for i in range(17)})


def test_shared_http_transport_rejects_falsey_non_mapping_headers_and_huge_timeout():
    from optic_research_common.http import get_json

    for invalid_headers in ([], 0, ""):
        with pytest.raises(ValueError, match="headers must be a mapping"):
            get_json("https://api.openalex.org/works", headers=invalid_headers)
    with pytest.raises(ValueError, match="timeout must be"):
        get_json("https://api.openalex.org/works", timeout=10**1_000)


def test_shared_http_transport_accepts_bounded_custom_header(monkeypatch):
    import json
    from unittest.mock import patch
    from optic_research_common.http import get_json

    class Response:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return None
        def read(self, limit):
            return json.dumps({"ok": True}).encode()[:limit]

    class Opener:
        request = None
        def open(self, request, *, timeout):
            self.request = request
            assert timeout == 2.5
            return Response()

    opener = Opener()
    with patch("urllib.request.build_opener", return_value=opener):
        assert get_json("https://api.openalex.org/works", timeout=2.5, headers={"X-Client-Tag": "optic"}) == {"ok": True}
    assert opener.request.get_header("X-client-tag") == "optic"


def test_shared_http_transport_retries_transient_status_with_bounded_delay(monkeypatch):
    import json
    import urllib.error
    from unittest.mock import patch
    from optic_research_common.http import get_json

    class Response:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return None
        def read(self, limit):
            return json.dumps({"ok": True}).encode()[:limit]

    class Opener:
        calls = 0
        def open(self, request, *, timeout):
            self.calls += 1
            if self.calls == 1:
                raise urllib.error.HTTPError(request.full_url, 503, "busy", {"Retry-After": "0"}, None)
            return Response()

    opener = Opener()
    sleeps = []
    monkeypatch.setattr("optic_research_common.http.time.sleep", sleeps.append)
    with patch("urllib.request.build_opener", return_value=opener):
        assert get_json("https://api.openalex.org/works", retries=1) == {"ok": True}
    assert opener.calls == 2
    assert sleeps == [0.0]


def test_shared_http_transport_rejects_oversized_and_non_object_json(monkeypatch):
    from unittest.mock import patch
    from optic_research_common.http import ResearchHTTPError, get_json

    class Response:
        def __init__(self, payload):
            self.payload = payload
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return None
        def read(self, limit):
            return self.payload[:limit]

    class Opener:
        def __init__(self, payload):
            self.payload = payload
        def open(self, request, *, timeout):
            return Response(self.payload)

    with patch("urllib.request.build_opener", return_value=Opener(b"{\"x\":1}")):
        with pytest.raises(ResearchHTTPError, match="size limit"):
            get_json("https://api.openalex.org/works", max_bytes=4, retries=0)
    with patch("urllib.request.build_opener", return_value=Opener(b"[]")):
        with pytest.raises(ResearchHTTPError, match="unexpected JSON structure"):
            get_json("https://api.openalex.org/works", retries=0)


def test_shared_http_transport_rejects_credential_and_cookie_headers():
    from optic_research_common.http import get_json

    for name in ("Proxy-Authorization", "Cookie"):
        with pytest.raises(ValueError, match="unsafe, or oversized"):
            get_json("https://api.openalex.org/works", headers={name: "sensitive"})


def test_shared_http_transport_normalizes_http_protocol_errors(monkeypatch):
    import http.client
    from unittest.mock import patch
    from optic_research_common.http import ResearchHTTPError, get_json

    class BrokenResponse:
        def __enter__(self): return self
        def __exit__(self, *args): return None
        def read(self, limit): raise http.client.IncompleteRead(b"partial")

    class Opener:
        def open(self, request, *, timeout): return BrokenResponse()

    monkeypatch.setattr("optic_research_common.http.time.sleep", lambda delay: None)
    with patch("urllib.request.build_opener", return_value=Opener()):
        with pytest.raises(ResearchHTTPError, match="network request failed"):
            get_json("https://api.openalex.org/works", retries=0)


def test_shared_http_transport_rejects_invalid_retry_and_size_bounds():
    from optic_research_common.http import get_json

    for kwargs in ({"max_bytes": True}, {"max_bytes": 6_000_000},
                   {"retries": True}, {"retries": 4}, {"timeout": float("inf")},
                   {"timeout": float("nan")}, {"headers": {"X-Test": "bad\x00value"}}):
        with pytest.raises(ValueError):
            get_json("https://api.openalex.org/works", **kwargs)


def test_shared_http_transport_rejects_redirect_without_following(monkeypatch):
    import urllib.error
    from unittest.mock import patch
    from optic_research_common.http import ResearchHTTPError, get_json

    class Opener:
        calls = 0
        def open(self, request, *, timeout):
            self.calls += 1
            raise urllib.error.HTTPError(request.full_url, 302, "redirect", {}, None)

    opener = Opener()
    with patch("urllib.request.build_opener", return_value=opener):
        with pytest.raises(ResearchHTTPError, match="HTTP 302"):
            get_json("https://api.openalex.org/works", retries=0)
    assert opener.calls == 1


def test_shared_http_transport_rejects_case_insensitive_duplicate_headers():
    from optic_research_common.http import get_json
    with pytest.raises(ValueError, match="unsafe, or oversized"):
        get_json(
            "https://api.openalex.org/works",
            headers={"X-Request-Tag": "one", "x-request-tag": "two"},
        )


def test_shared_http_transport_rejects_bad_urls_and_header_mappings():
    from optic_research_common.http import get_json
    for url in (None, "http://api.openalex.org/works", "https://evil.example/", "https://user@api.openalex.org/works", "https://api.openalex.org:bad/works"):
        with pytest.raises(ValueError):
            get_json(url)
    for headers in ([], 0, "x", {"bad key": "value"}, {"X-Long": "x" * 2_049}):
        with pytest.raises(ValueError):
            get_json("https://api.openalex.org/works", headers=headers)


def test_shared_http_transport_retry_after_date_and_invalid_values(monkeypatch):
    import datetime
    from optic_research_common.http import _retry_delay
    assert 0 <= _retry_delay("0.25", 0) <= 0.25
    assert 0 <= _retry_delay("not-a-date", 1) <= 1.0
    assert 0 <= _retry_delay(None, 2) <= 2.0
    future = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=1)).strftime("%a, %d %b %Y %H:%M:%S GMT")
    assert 0 <= _retry_delay(future, 0) <= 1.1


def test_shared_http_transport_maps_http_statuses(monkeypatch):
    import urllib.error
    from unittest.mock import patch
    from optic_research_common.http import ResearchHTTPError, get_json

    class Opener:
        def __init__(self, code): self.code = code
        def open(self, request, *, timeout):
            raise urllib.error.HTTPError(request.full_url, self.code, "failure", {}, None)

    for code, message in ((429, "rate limit"), (404, "not found"), (401, "authentication"),
                          (500, "unavailable"), (418, "HTTP 418")):
        with patch("urllib.request.build_opener", return_value=Opener(code)):
            with pytest.raises(ResearchHTTPError, match=message):
                get_json("https://api.openalex.org/works", retries=0)


def test_shared_http_transport_retries_network_failure_once(monkeypatch):
    import urllib.error
    from unittest.mock import patch
    from optic_research_common.http import get_json

    class Opener:
        calls = 0
        def open(self, request, *, timeout):
            self.calls += 1
            if self.calls == 1:
                raise urllib.error.URLError("offline")
            class Response:
                def __enter__(self): return self
                def __exit__(self, *args): return None
                def read(self, limit): return b'{"ok":true}'
            return Response()

    opener = Opener()
    sleeps = []
    monkeypatch.setattr("optic_research_common.http.time.sleep", sleeps.append)
    with patch("urllib.request.build_opener", return_value=opener):
        assert get_json("https://api.openalex.org/works", retries=1) == {"ok": True}
    assert opener.calls == 2 and sleeps == [0.5]


def test_shared_http_remaining_validation_and_json_error_branches():
    from unittest.mock import patch
    from optic_research_common.http import get_json, ResearchHTTPError, _NoRedirect, _retry_delay
    assert _NoRedirect().redirect_request(None, None, 302, "Found", {}, "https://evil.test") is None
    assert 0 <= _retry_delay("Fri, 01 Jan 2030 00:00:00", 0) <= 8
    with pytest.raises(ValueError, match="timeout"):
        get_json("https://api.openalex.org/works", timeout=True)
    class BadJsonResponse:
        def __enter__(self): return self
        def __exit__(self, *args): return None
        def read(self, limit): return b"{bad-json"
    class Opener:
        def open(self, request, *, timeout): return BadJsonResponse()
    with patch("urllib.request.build_opener", return_value=Opener()):
        with pytest.raises(ResearchHTTPError, match="invalid JSON"):
            get_json("https://api.openalex.org/works", retries=0)


def test_shared_http_query_and_limit_validators_cover_invalid_values():
    from optic_research_common.http import checked_limit, checked_query
    for value in (True, 0, 101, "10"):
        with pytest.raises(ValueError):
            checked_limit(value)
    for value in (None, "", "  ", "x" * 513):
        with pytest.raises(ValueError):
            checked_query(value)
    assert checked_limit(100) == 100
    assert checked_query("  valid  ") == "valid"
