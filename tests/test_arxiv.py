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
