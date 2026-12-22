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
