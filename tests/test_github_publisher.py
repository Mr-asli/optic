from optic_research_monitor.github import publish_snapshot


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
    result = publish_snapshot(snapshot, repository="owner/repo", token="test-token", min_score=50, max_issues=5)
    assert result == {"created": 1, "skipped_duplicates": 1, "eligible": 2}
    assert [call[1] for call in calls].count("GET") == 1
    assert [call[1] for call in calls].count("POST") == 1


def test_publisher_rejects_invalid_repository_and_missing_token():
    import pytest
    with pytest.raises(ValueError):
        publish_snapshot({"items": []}, repository="bad", token="token")
    with pytest.raises(ValueError):
        publish_snapshot({"items": []}, repository="owner/repo", token=" ")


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
        publish_snapshot(snapshot, repository="owner/repo", token="test-token")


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
