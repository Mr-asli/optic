import pytest
from optic_research_monitor.github import publish_snapshot


def _fake_github_token():
    return "unit-test-token"


def _blank_github_token():
    return " "


def test_publisher_deduplicates_and_limits(monkeypatch):
    calls = []
    def fake_request(url, token, *, method="GET", payload=None, timeout=20.0):
        calls.append((url, method, payload))
        if "/search/issues?" in url:
            return {"items": [{"body": "Signal fingerprint: `marker-duplicate`"}]}
        return {"number": 1}
    monkeypatch.setattr("optic_research_monitor.github._request", fake_request)
    monkeypatch.setattr("optic_research_monitor.github._marker", lambda item_id: f"<!-- marker-{item_id} -->")
    snapshot = {"items": [
        {"id": "new", "title": "New finding", "summary": "abstract", "authors": ["A. Author"], "updated": "2026-01-01", "url": "https://arxiv.org/abs/1", "source": "arXiv", "published": "2026-01-01", "relevance_score": 90, "relevance_reasons": ["memory"]},
        {"id": "duplicate", "title": "Existing finding", "summary": "abstract", "authors": ["A. Author"], "updated": "2026-01-01", "url": "https://arxiv.org/abs/2", "source": "arXiv", "published": "2026-01-01", "relevance_score": 80, "relevance_reasons": []},
    ]}
    result = publish_snapshot(snapshot, repository="owner/repo", token=_fake_github_token(), min_score=50, max_issues=5)
    assert result == {"created": 1, "skipped_duplicates": 1, "eligible": 2}
    assert [call[1] for call in calls].count("GET") == 1
    assert [call[1] for call in calls].count("POST") == 1


def test_publisher_rejects_invalid_repository_and_missing_token():
    import pytest
    with pytest.raises(ValueError):
        publish_snapshot({"items": []}, repository="bad", token=_fake_github_token())
    with pytest.raises(ValueError):
        publish_snapshot({"items": []}, repository="owner/repo", token=_blank_github_token())


def test_arxiv_versions_share_one_notification_fingerprint():
    from optic_research_monitor.github import _marker

    assert _marker("2601.01234v1") == _marker("2601.01234v2")


def test_doi_suffix_is_not_mistaken_for_arxiv_version():
    from optic_research_monitor.github import _marker

    assert _marker("10.5555/paper-v1") != _marker("10.5555/paper-v2")


def test_publisher_fails_closed_when_deduplication_search_shape_is_invalid(monkeypatch):
    import pytest

    monkeypatch.setattr("optic_research_monitor.github._request", lambda *args, **kwargs: {})
    snapshot = {"items": [{
        "id": "new", "title": "New finding", "summary": "abstract", "authors": [],
        "updated": "2026-01-01", "published": "2026-01-01", "url": "https://arxiv.org/abs/1",
        "source": "arXiv", "relevance_score": 90, "relevance_reasons": ["memory"],
    }]}
    from optic_research_monitor.github import GitHubPublishError
    with pytest.raises(GitHubPublishError):
        publish_snapshot(snapshot, repository="owner/repo", token=_fake_github_token())


def test_github_request_uses_no_redirect_and_never_forwards_bearer_token(monkeypatch):
    import urllib.error
    from email.message import Message
    import pytest
    from optic_research_monitor.github import GitHubPublishError, _NoRedirect, _request

    redirect = _NoRedirect().redirect_request(
        None, None, 302, "Found", Message(), "https://attacker.example/collect",
    )
    assert redirect is None

    captured = {}
    class FakeOpener:
        def open(self, request, timeout):
            captured["url"] = request.full_url
            captured["authorization"] = request.get_header("Authorization")
            captured["timeout"] = timeout
            headers = Message()
            headers["Location"] = "https://attacker.example/collect"
            raise urllib.error.HTTPError(request.full_url, 302, "Found", headers, None)

    def fake_build_opener(handler):
        assert handler is _NoRedirect
        return FakeOpener()

    monkeypatch.setattr("optic_research_monitor.github.urllib.request.build_opener", fake_build_opener)
    with pytest.raises(GitHubPublishError, match="HTTP 302"):
        _request("https://api.github.com/repos/owner/repo/issues", "sensitive-token")
    assert captured["authorization"] == "Bearer sensitive-token"
    assert captured["url"].startswith("https://api.github.com/")


def test_github_request_rejects_non_api_origins_before_sending_token():
    import pytest
    from optic_research_monitor.github import _request

    with pytest.raises(ValueError, match="official HTTPS API origin"):
        _request("https://attacker.example/collect", "sensitive-token")


def test_publisher_treats_external_text_as_inert_markdown(monkeypatch):
    calls = []

    def fake_request(url, token, *, method="GET", payload=None, timeout=20.0):
        calls.append((method, payload))
        return {"items": []} if method == "GET" else {"number": 1}

    monkeypatch.setattr("optic_research_monitor.github._request", fake_request)
    snapshot = {"items": [{
        "id": "untrusted", "title": "[title](https://attacker.example) @here",
        "summary": "<img src=x onerror=alert(1)>\n[click](https://attacker.example) @everyone",
        "authors": ["<script>alert(1)</script>"], "updated": "2026-01-01",
        "published": "2026-01-01", "url": "https://arxiv.org/abs/1",
        "source": "arXiv", "relevance_score": 90, "relevance_reasons": ["**injected**"],
    }]}
    result = publish_snapshot(snapshot, repository="owner/repo", token=_fake_github_token())
    assert result["created"] == 1
    title = calls[-1][1]["title"]
    body = calls[-1][1]["body"]
    assert "<img" not in body and "<script" not in body
    assert "@\u200bhere" in title and "@\u200beveryone" in body
    assert r"\[click\]" in body


def test_publisher_percent_encodes_markdown_delimiters_in_external_urls(monkeypatch):
    calls = []

    def fake_request(url, token, *, method="GET", payload=None, timeout=20.0):
        calls.append((method, payload))
        return {"items": []} if method == "GET" else {"number": 1}

    monkeypatch.setattr("optic_research_monitor.github._request", fake_request)
    snapshot = {"items": [{
        "id": "url-injection", "title": "Paper", "summary": "Abstract", "authors": [],
        "updated": "2026-01-01", "published": "2026-01-01",
        "url": "https://arxiv.org/abs/1)[click](javascript:alert(1))",
        "source": "arXiv", "relevance_score": 90, "relevance_reasons": [],
    }]}
    result = publish_snapshot(snapshot, repository="owner/repo", token=_fake_github_token())
    assert result["created"] == 1
    body = calls[-1][1]["body"]
    assert "](javascript:" not in body
    assert "https://arxiv.org/abs/1%29%5Bclick%5D%28javascript:alert%281%29%29" in body


def test_github_publisher_timeout_overflow_is_rejected_as_input_error():
    from optic_research_monitor.github import _request
    with pytest.raises(ValueError, match="timeout"):
        _request("https://api.github.com/repos/a/b", "token", timeout=10**1_000)


def test_github_request_rejects_control_characters_in_token():
    from optic_research_monitor.github import _request
    with pytest.raises(ValueError, match="token"):
        _request("https://api.github.com/repos/a/b", "token\x00bad")


def test_github_request_validates_method_timeout_payload_and_url_bounds():
    from optic_research_monitor.github import _request
    cases = [
        ("https://api.github.com:0/repos/a/b", "token", {"timeout": 1}),
        ("https://api.github.com/repos/a/b", "token", {"method": "DELETE"}),
        ("https://api.github.com/repos/a/b", "token", {"timeout": float("inf")}),
        ("https://api.github.com/repos/a/b", "token", {"timeout": True}),
        ("https://api.github.com/repos/a/b", "token", {"payload": {"x": float("nan")}}),
        ("https://api.github.com/repos/a/b", "token", {"payload": {"x": "x" * 1_000_001}}),
    ]
    for url, token, kwargs in cases:
        with pytest.raises(ValueError):
            _request(url, token, **kwargs)
    with pytest.raises(ValueError, match="bounded"):
        _request("https://api.github.com/" + "x" * 9_000, "token")


def test_github_request_normalizes_response_failures(monkeypatch):
    import urllib.error
    from unittest.mock import patch
    from optic_research_monitor.github import GitHubPublishError, _request

    class Response:
        def __init__(self, data): self.data = data
        def __enter__(self): return self
        def __exit__(self, *args): return None
        def read(self, limit): return self.data[:limit]

    class Opener:
        def __init__(self, data): self.data = data
        def open(self, request, timeout): return Response(self.data)

    with patch("urllib.request.build_opener", return_value=Opener(b"[]")):
        with pytest.raises(GitHubPublishError, match="JSON shape"):
            _request("https://api.github.com/repos/a/b", "token")
    with patch("urllib.request.build_opener", return_value=Opener(b"not-json")):
        with pytest.raises(GitHubPublishError, match="request failed"):
            _request("https://api.github.com/repos/a/b", "token")
    with patch("urllib.request.build_opener", return_value=Opener(b"x" * 2_000_001)):
        with pytest.raises(GitHubPublishError, match="safety limit"):
            _request("https://api.github.com/repos/a/b", "token")

    class ErrorOpener:
        def open(self, request, timeout):
            raise urllib.error.HTTPError(request.full_url, 500, "failure", {}, None)
    with patch("urllib.request.build_opener", return_value=ErrorOpener()):
        with pytest.raises(GitHubPublishError, match="HTTP 500"):
            _request("https://api.github.com/repos/a/b", "token")


def test_github_safe_external_url_rejects_malformed_and_unsafe_values():
    from optic_research_monitor.github import _safe_http_link
    assert _safe_http_link("javascript:alert(1)") == "`invalid source URL`"
    assert _safe_http_link("https://user:pass@example.org/paper") == "`invalid source URL`"
    assert _safe_http_link("https://example.org:bad/paper") == "`invalid source URL`"
    assert _safe_http_link("https://example.org/a b") == "`invalid source URL`"


def test_publisher_rejects_invalid_limits_and_duplicate_ids(monkeypatch):
    from optic_research_monitor.github import publish_snapshot
    valid = {"id": "x", "title": "T", "summary": "S", "authors": [],
             "updated": "2026-01-01", "published": "2026-01-01",
             "url": "https://arxiv.org/abs/1", "source": "arXiv",
             "relevance_score": 90, "relevance_reasons": []}
    for kwargs in ({"min_score": True}, {"min_score": 101}, {"max_issues": 0},
                   {"max_issues": 21}, {"timeout": 10**1_000}):
        with pytest.raises(ValueError):
            publish_snapshot({"items": []}, repository="owner/repo", token=_fake_github_token(), **kwargs)
    with pytest.raises(ValueError, match="duplicate"):
        publish_snapshot({"items": [valid, dict(valid)]}, repository="owner/repo", token=_fake_github_token())
    with pytest.raises(ValueError, match="items array"):
        publish_snapshot({}, repository="owner/repo", token=_fake_github_token())


def test_github_request_success_and_remaining_url_validation():
    from unittest.mock import patch
    from optic_research_monitor.github import _request
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): return None
        def read(self, limit): return b'{"ok":true}'
    class Opener:
        def open(self, request, timeout): return Response()
    with patch("urllib.request.build_opener", return_value=Opener()):
        assert _request("https://api.github.com/repos/a/b", "token") == {"ok": True}
    for url in ("https://api.github.com:bad/repos/a/b", "https://user@api.github.com/repos/a/b", "https://api.github.com/repos/a/b#fragment"):
        with pytest.raises(ValueError):
            _request(url, "token")


def test_github_markdown_helpers_and_publisher_empty_and_max_issue_paths():
    from unittest.mock import patch
    from optic_research_monitor.github import _safe_quote, _safe_inline, publish_snapshot
    assert _safe_quote(None, 100) == "> None"
    assert _safe_quote("", 100) == "> (not provided)"
    assert _safe_inline(None, 10) == "None"
    assert publish_snapshot({"items": []}, repository="owner/repo", token=_fake_github_token())["eligible"] == 0
    items = []
    for index in range(3):
        items.append({"id": f"id-{index}", "title": "T", "summary": "S", "authors": [],
                      "published": "2026-01-01", "updated": "2026-01-01", "url": "https://arxiv.org/abs/1",
                      "source": "arXiv", "relevance_score": 90, "relevance_reasons": []})
    calls = []
    def fake_request(url, token, **kwargs):
        calls.append(url)
        if "search/issues" in url:
            return {"items": []}
        return {"number": len(calls)}
    with patch("optic_research_monitor.github._request", side_effect=fake_request):
        result = publish_snapshot({"items": items}, repository="owner/repo", token=_fake_github_token(), max_issues=1)
    assert result["created"] == 1
    assert len(calls) == 2


def test_publisher_rejects_timeout_types_ranges_and_oversized_snapshot():
    from optic_research_monitor.github import publish_snapshot
    with pytest.raises(ValueError, match="timeout"):
        publish_snapshot({"items": []}, repository="owner/repo", token=_fake_github_token(), timeout=True)
    with pytest.raises(ValueError, match="timeout"):
        publish_snapshot({"items": []}, repository="owner/repo", token=_fake_github_token(), timeout=float("inf"))
    items = [{"id": str(index), "title": "T", "summary": "S", "authors": [],
              "published": "2026-01-01", "updated": "2026-01-01", "url": "https://example.org",
              "source": "source", "relevance_score": 1, "relevance_reasons": []}
             for index in range(501)]
    with pytest.raises(ValueError, match="cannot process more than"):
        publish_snapshot({"items": items}, repository="owner/repo", token=_fake_github_token())


def test_github_request_rejects_unhashable_method_type():
    from optic_research_monitor.github import _request
    with pytest.raises(ValueError, match="method"):
        _request("https://api.github.com/repos/a/b", "token", method=[])
