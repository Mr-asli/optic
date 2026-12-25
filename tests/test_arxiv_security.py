from __future__ import annotations

import urllib.error
from urllib.request import Request

import pytest

from optic_research_agent.arxiv import ArxivSource
from optic_research_monitor.arxiv import parse_arxiv_feed

ATOM = "http://www.w3.org/2005/Atom"


def _feed(raw_id: str, *, alternate: str | None = None) -> bytes:
    link = f'<link rel="alternate" href="{alternate}" />' if alternate else ""
    return (
        f'<feed xmlns="{ATOM}"><entry><id>{raw_id}</id><title>Paper</title>{link}'
        "</entry></feed>"
    ).encode("utf-8")


@pytest.mark.parametrize(
    "raw_id",
    [
        "https://arxiv.org.evil.example/abs/2601.01234",
        "https://user@arxiv.org/abs/2601.01234",
        "https://arxiv.org:444/abs/2601.01234",
        "https://arxiv.org:8443/abs/2601.01234",
        "https://arxiv.org:/abs/2601.01234",
        "https://arxiv.org/abs/2601.01234?next=https://evil.example",
        "https://arxiv.org/abs/2601.01234?",
        "https://arxiv.org/abs/2601.01234#fragment",
        "file:///abs/2601.01234",
        "https://arxiv.org/abs/not-an-arxiv-id",
    ],
)
def test_monitor_discards_untrusted_or_invalid_atom_ids(raw_id: str) -> None:
    assert parse_arxiv_feed(_feed(raw_id)) == []


@pytest.mark.parametrize(
    ("item_id", "canonical_id"),
    [("astro-ph/9901001v3", "astro-ph/9901001"), ("2301.56789v2", "2301.56789")],
)
def test_monitor_preserves_legacy_and_modern_versioned_ids(
    item_id: str, canonical_id: str
) -> None:
    result = parse_arxiv_feed(_feed(f"https://arxiv.org/abs/{item_id}"))
    assert len(result) == 1
    assert result[0].id == item_id
    assert result[0].url == f"https://arxiv.org/abs/{canonical_id}"


@pytest.mark.parametrize(
    "alternate",
    [
        "https://arxiv.org.evil.example/abs/2601.01234",
        "https://user@arxiv.org/abs/2601.01234",
        "https://arxiv.org:444/abs/2601.01234",
        "https://arxiv.org:/abs/2601.01234",
        "http://arxiv.org/abs/2601.01234",
        "https://arxiv.org/abs/2601.99999",
    ],
)
def test_monitor_rejects_untrusted_or_mismatched_alternate_links(alternate: str) -> None:
    result = parse_arxiv_feed(
        _feed("https://arxiv.org/abs/2601.01234v2", alternate=alternate)
    )
    assert result[0].url == "https://arxiv.org/abs/2601.01234"


def test_monitor_accepts_only_same_paper_https_alternate() -> None:
    result = parse_arxiv_feed(
        _feed(
            "https://arxiv.org/abs/2601.01234v2",
            alternate="https://arxiv.org/abs/2601.01234",
        )
    )
    assert result[0].url == "https://arxiv.org/abs/2601.01234"


@pytest.mark.parametrize(
    "raw_id",
    [
        "https://arxiv.org.evil.example/abs/2601.01234",
        "https://user@arxiv.org/abs/2601.01234",
        "https://arxiv.org:444/abs/2601.01234",
        "https://arxiv.org:8443/abs/2601.01234",
        "https://arxiv.org:/abs/2601.01234",
        "https://arxiv.org/abs/2601.01234?next=https://evil.example",
        "file:///abs/2601.01234",
        "https://arxiv.org/abs/not-an-arxiv-id",
    ],
)
def test_agent_discards_untrusted_or_invalid_atom_ids(monkeypatch, raw_id: str) -> None:
    import optic_research_agent.arxiv as module

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self, limit: int) -> bytes:
            return _feed(raw_id)

    monkeypatch.setattr(module, "_open_no_redirect", lambda request, timeout: Response())
    monkeypatch.setattr(module, "sleep", lambda seconds: None)
    monkeypatch.setattr(module, "monotonic", lambda: 100.0)
    monkeypatch.setattr(ArxivSource, "_last_request_finished", None)
    assert ArxivSource().search("query", limit=1) == []


@pytest.mark.parametrize(
    ("item_id", "canonical_id"),
    [("astro-ph/9901001v3", "astro-ph/9901001v3"), ("2301.56789v2", "2301.56789v2")],
)
def test_agent_preserves_legacy_and_modern_versioned_ids(
    monkeypatch, item_id: str, canonical_id: str
) -> None:
    import optic_research_agent.arxiv as module

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self, limit: int) -> bytes:
            return _feed(f"http://arxiv.org/abs/{item_id}")

    monkeypatch.setattr(module, "_open_no_redirect", lambda request, timeout: Response())
    monkeypatch.setattr(module, "sleep", lambda seconds: None)
    monkeypatch.setattr(module, "monotonic", lambda: 100.0)
    monkeypatch.setattr(ArxivSource, "_last_request_finished", None)
    items = ArxivSource().search("query", limit=1)
    assert len(items) == 1
    assert items[0].item_id == canonical_id
    assert items[0].url == f"https://arxiv.org/abs/{canonical_id}"


@pytest.mark.parametrize("status", [301, 302, 307, 308])
def test_monitor_fetch_does_not_follow_redirects(monkeypatch, status: int) -> None:
    import optic_research_monitor.arxiv as module
    from optic_research_monitor.errors import ResearchSourceError

    opened: list[str] = []
    handlers = []

    class Opener:
        def open(self, request, timeout):
            opened.append(request.full_url)
            raise urllib.error.HTTPError(
                request.full_url, status, "redirect denied", {}, None
            )

    def build_opener(handler):
        handlers.append(handler)
        return Opener()

    monkeypatch.setattr(module.urllib.request, "build_opener", build_opener)
    with pytest.raises(ResearchSourceError, match="Could not reach arXiv"):
        module.fetch_arxiv("all:memory", max_results=1)

    assert len(opened) == 1
    assert len(handlers) == 1
    assert handlers[0]().redirect_request(
        Request("https://export.arxiv.org/api/query"), None, status,
        "redirect", {}, "https://evil.example/target"
    ) is None


@pytest.mark.parametrize("status", [301, 302, 307, 308])
def test_agent_fetch_does_not_follow_redirects(monkeypatch, status: int) -> None:
    import optic_research_agent.arxiv as module

    opened: list[str] = []
    handlers = []

    class Opener:
        def open(self, request, timeout):
            opened.append(request.full_url)
            raise urllib.error.HTTPError(
                request.full_url, status, "redirect denied", {}, None
            )

    def build_opener(handler):
        handlers.append(handler)
        return Opener()

    monkeypatch.setattr(module.urllib.request, "build_opener", build_opener)
    monkeypatch.setattr(module, "sleep", lambda seconds: None)
    monkeypatch.setattr(module, "monotonic", lambda: 100.0)
    monkeypatch.setattr(ArxivSource, "_last_request_finished", None)
    with pytest.raises(RuntimeError, match="arXiv request failed"):
        ArxivSource().search("memory", limit=1)

    assert len(opened) == 1
    assert len(handlers) == 1
    assert handlers[0]().redirect_request(
        Request("https://export.arxiv.org/api/query"), None, status,
        "redirect", {}, "https://evil.example/target"
    ) is None
