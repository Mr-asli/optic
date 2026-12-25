from __future__ import annotations

import pytest
from optic_research_agent.models import Assessment, ProjectProfile, ResearchItem, json_value


def _item(**kwargs):
    values = dict(item_id="p1", title="Paper", abstract="Abstract", url="https://example.org/paper", source="arXiv")
    values.update(kwargs)
    return ResearchItem(**values)


def test_project_profile_validates_and_freezes_all_sections():
    for kwargs in ({"project_id": "", "mission": "m", "research_areas": ()},
                   {"project_id": "p", "mission": " ", "research_areas": ()},
                   {"project_id": "p", "mission": "m", "research_areas": [""]},
                   {"project_id": "p", "mission": "m", "research_areas": ["x"] * 101}):
        with pytest.raises(ValueError):
            ProjectProfile(**kwargs)
    profile = ProjectProfile("p", "m", ["memory"], current_capabilities=["retrieval"])
    assert profile.research_areas == ("memory",)
    assert profile.current_capabilities == ("retrieval",)


def test_research_item_validates_fields_and_detaches_metadata():
    for kwargs in ({"item_id": "", "title": "t", "abstract": "", "url": "https://x", "source": "s"},
                   {"item_id": "p", "title": "", "abstract": "", "url": "https://x", "source": "s"},
                   {"item_id": "p", "title": "t", "abstract": "x" * 100_001, "url": "https://x", "source": "s"},
                   {"item_id": "p", "title": "t", "abstract": "", "url": "https://x", "source": "s", "authors": [1]},
                   {"item_id": "p", "title": "t", "abstract": "", "url": "https://x", "source": "s", "metadata": {"x": float("nan")}}):
        with pytest.raises(ValueError):
            ResearchItem(**kwargs)
    original = {"nested": ["x"]}
    item = _item(metadata=original)
    original["nested"].append("y")
    assert item.metadata["nested"] == ("x",)
    assert json_value(item.metadata) == {"nested": ["x"]}
    with pytest.raises(TypeError):
        item.metadata["new"] = "x"


def test_assessment_validates_scores_sequences_and_status():
    item = _item()
    base = dict(item=item, relevance=0.5, matched_topics=("memory",), summary="summary", potential_impact="impact")
    for kwargs in ({"relevance": True}, {"relevance": 2}, {"confidence": float("nan")},
                   {"summary": "x" * 10_001}, {"potential_impact": "x" * 4_001},
                   {"risks": ["x"] * 101}, {"suggested_experiments": [1]}, {"status": "unknown"}):
        with pytest.raises(ValueError):
            Assessment(**{**base, **kwargs})
    assessment = Assessment(**base, risks=["risk"], suggested_experiments=["test"])
    assert assessment.risks == ("risk",)
    assert assessment.suggested_experiments == ("test",)


def test_assessment_rejects_invalid_item_status_and_created_at_types():
    item = _item()
    base = dict(item=item, relevance=0.5, matched_topics=("memory",), summary="summary", potential_impact="impact")
    for invalid_item in (None, "not-a-research-item", object()):
        with pytest.raises(TypeError, match="assessment item"):
            Assessment(**{**base, "item": invalid_item})
    for invalid_status in (None, [], {}, 1):
        with pytest.raises(TypeError, match="status"):
            Assessment(**{**base, "status": invalid_status})
    for invalid_status in ("unknown", ""):
        with pytest.raises(ValueError, match="status"):
            Assessment(**{**base, "status": invalid_status})
    for invalid_created_at in (None, 123, [], {}):
        with pytest.raises(TypeError, match="created_at"):
            Assessment(**{**base, "created_at": invalid_created_at})
    for invalid_created_at in ("", " " , "x" * 101):
        with pytest.raises(ValueError, match="created_at"):
            Assessment(**{**base, "created_at": invalid_created_at})


def test_assessment_accepts_all_existing_status_values():
    item = _item()
    base = dict(item=item, relevance=0.5, matched_topics=(), summary="summary", potential_impact="impact")
    for status in ("candidate", "reviewed", "accepted", "rejected", "deferred"):
        assert Assessment(**base, status=status).status == status
