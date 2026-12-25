import pytest
from optic_research_common.models import ResearchRecord


def _record(**kwargs):
    values = dict(record_id="id", title="Title", abstract="Abstract", authors=["A"],
                  published_at="2026-01-01", updated_at="2026-01-02", url="https://example.org/paper",
                  source="OpenAlex", categories=["AI"])
    values.update(kwargs)
    return ResearchRecord(**values)


def test_shared_research_record_freezes_lists_and_validates_text_fields():
    record = _record()
    assert record.authors == ("A",)
    assert record.categories == ("AI",)
    for kwargs in ({"record_id": " "}, {"title": ""}, {"url": "http://example.org"},
                   {"url": "https://user:pass@example.org"}, {"source": ""},
                   {"abstract": "x" * 100_001}, {"authors": [1]}, {"categories": ["x" * 1_001]},
                   {"published_at": "x" * 257}):
        with pytest.raises(ValueError):
            _record(**kwargs)
