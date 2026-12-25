from optic_research_monitor.arxiv import parse_arxiv_feed, score_relevance

FEED = b'''<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
 <entry>
  <id>https://arxiv.org/abs/2601.01234v1</id>
  <updated>2026-01-02T10:00:00Z</updated><published>2026-01-01T10:00:00Z</published>
  <title>Memory consolidation for reasoning agents</title>
  <summary>We study long-term memory consolidation in reasoning agents.</summary>
  <author><name>A. Researcher</name></author>
  <category term="cs.AI"/><category term="cs.CL"/>
  <arxiv:primary_category term="cs.AI"/>
  <link href="https://arxiv.org/abs/2601.01234" rel="alternate" type="text/html"/>
 </entry>
</feed>'''


def test_parse_arxiv_feed_normalizes_record():
    items = parse_arxiv_feed(FEED)
    assert len(items) == 1
    assert items[0].id == "2601.01234v1"
    assert items[0].authors == ["A. Researcher"]
    assert items[0].primary_category == "cs.AI"
    assert items[0].url == "https://arxiv.org/abs/2601.01234"


def test_keyword_scoring_is_transparent():
    item = parse_arxiv_feed(FEED)[0]
    scored = score_relevance([item], ["memory consolidation", "reasoning", "dreaming"])[0]
    assert scored.relevance_reasons == ["memory consolidation", "reasoning"]
    assert scored.relevance_score == 67


def test_rejects_xml_doctype_and_non_atom_feed():
    import pytest
    from optic_research_monitor.arxiv import ResearchSourceError
    with pytest.raises(ResearchSourceError):
        parse_arxiv_feed(b"<!DOCTYPE feed [<!ENTITY x 'bad'>]><feed/>")
    with pytest.raises(ResearchSourceError):
        parse_arxiv_feed(b"<html/>")


def test_empty_keyword_list_is_safe():
    item = parse_arxiv_feed(FEED)[0]
    assert score_relevance([item], ["", "  "])[0].relevance_score == 0


def test_duplicate_feed_entries_are_ignored():
    duplicated = FEED.replace(b"</feed>", FEED[FEED.find(b" <entry>"):FEED.rfind(b"</feed>")] + b"</feed>")
    assert len(parse_arxiv_feed(duplicated)) == 1


def test_rejects_non_utf8_xml_even_if_doctype_is_encoded():
    import pytest
    from optic_research_monitor.arxiv import ResearchSourceError

    payload = '<?xml version="1.0"?><!DOCTYPE feed><feed/>'.encode("utf-16")
    with pytest.raises(ResearchSourceError):
        parse_arxiv_feed(payload)


def test_arxiv_monitor_rejects_extreme_timeout_and_pause_as_input_errors():
    import pytest
    from optic_research_monitor.arxiv import fetch_arxiv
    with pytest.raises(ValueError, match="timeout"):
        fetch_arxiv("all:test", timeout=10**1_000)
    with pytest.raises(ValueError, match="pause"):
        fetch_arxiv("all:test", pause=10**1_000)


def test_fetch_arxiv_validates_query_limits_and_numeric_inputs():
    import pytest
    from optic_research_monitor.arxiv import fetch_arxiv
    for args, kwargs in [(("",), {}), (("x" * 2_049,), {}), (("all:test",), {"max_results": 0}),
                         (("all:test",), {"max_results": True}), (("all:test",), {"timeout": True}),
                         (("all:test",), {"timeout": float("inf")}), (("all:test",), {"pause": -1}),
                         (("all:test",), {"pause": float("nan")})]:
        with pytest.raises(ValueError):
            fetch_arxiv(*args, **kwargs)


def test_fetch_arxiv_success_uses_timeout_and_pause(monkeypatch):
    from unittest.mock import patch
    import optic_research_monitor.arxiv as module
    captured = {}

    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): return None
        def read(self, limit): return FEED

    def fake_urlopen(request, *, timeout):
        captured["url"] = request.full_url
        captured["timeout"] = timeout
        return Response()

    sleeps = []
    monkeypatch.setattr(module.time, "sleep", sleeps.append)
    with patch("optic_research_monitor.arxiv._open_no_redirect", side_effect=fake_urlopen):
        result = module.fetch_arxiv("all:memory", max_results=1, timeout=4.5, pause=0.25)
    assert len(result) == 1
    assert captured["timeout"] == 4.5
    assert "max_results=1" in captured["url"]
    assert sleeps == [0.25]


def test_fetch_arxiv_normalizes_network_failure_and_bounds_response():
    import urllib.error
    from unittest.mock import patch
    import pytest
    from optic_research_monitor.arxiv import ResearchSourceError, fetch_arxiv, MAX_RESPONSE_BYTES

    with patch("optic_research_monitor.arxiv._open_no_redirect", side_effect=urllib.error.URLError("offline")):
        with pytest.raises(ResearchSourceError, match="Could not reach arXiv"):
            fetch_arxiv("all:memory")

    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): return None
        def read(self, limit): return b"x" * (MAX_RESPONSE_BYTES + 1)
    with patch("optic_research_monitor.arxiv._open_no_redirect", return_value=Response()):
        with pytest.raises(ResearchSourceError, match="5 MB"):
            fetch_arxiv("all:memory")


def test_arxiv_parser_rejects_non_bytes_and_oversized_payload():
    import pytest
    from optic_research_monitor.arxiv import parse_arxiv_feed, ResearchSourceError, MAX_RESPONSE_BYTES
    with pytest.raises(TypeError):
        parse_arxiv_feed("<feed/>")
    with pytest.raises(ResearchSourceError, match="5 MB"):
        parse_arxiv_feed(b"x" * (MAX_RESPONSE_BYTES + 1))


def test_arxiv_parser_handles_malformed_xml_and_entry_edge_cases():
    import pytest
    from optic_research_monitor.arxiv import parse_arxiv_feed, ResearchSourceError
    with pytest.raises(ResearchSourceError, match="valid XML"):
        parse_arxiv_feed(b"<feed><broken></feed>")
    entries = "".join(
        f'<entry><id>https://arxiv.org/abs/2601.{i:05d}v1</id><title>Paper {i}</title><summary>Abstract</summary></entry>'
        for i in range(101)
    )
    payload = f'<feed xmlns="http://www.w3.org/2005/Atom">{entries}</feed>'.encode()
    with pytest.raises(ResearchSourceError, match="more than 100"):
        parse_arxiv_feed(payload)
    empty = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Missing ID</title></entry><entry><id>id</id></entry></feed>'
    assert parse_arxiv_feed(empty) == []


def test_arxiv_pause_and_relevance_validation(monkeypatch):
    import pytest
    import optic_research_monitor.arxiv as module
    from optic_research_monitor.models import ResearchItem
    for pause in (True, "1"):
        with pytest.raises(ValueError):
            module.fetch_arxiv("all:test", pause=pause)
    with pytest.raises(ValueError):
        module.score_relevance([], "not-list")
    with pytest.raises(ValueError):
        module.score_relevance([], ["x" * 121])
    with pytest.raises(ValueError):
        module.score_relevance(["bad"], ["x"])
    with pytest.raises(ValueError):
        module.score_relevance((ResearchItem(id=str(i), title="x", summary="s", authors=[], published="", updated="", url="https://example.org", categories=[], primary_category="") for i in range(501)), ["x"])


def test_arxiv_parser_replaces_non_arxiv_alternate_links():
    from optic_research_monitor.arxiv import parse_arxiv_feed
    payload = b'''<feed xmlns="http://www.w3.org/2005/Atom"><entry>
      <id>https://arxiv.org/abs/2601.01234v2</id><title>Paper</title>
      <link rel="alternate" href="https://evil.example/redirect" />
    </entry></feed>'''
    result = parse_arxiv_feed(payload)
    assert result[0].url == "https://arxiv.org/abs/2601.01234"
