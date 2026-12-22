import json
from pathlib import Path

from optic_research_monitor.dashboard import render_dashboard
from optic_research_monitor.models import ResearchItem
from optic_research_monitor.storage import load_snapshot, save_snapshot


def sample_item():
    return ResearchItem(
        id="2601.01234", title="A safe <title> & robust agent", summary="A sample abstract.",
        authors=["A. Researcher"], published="2026-01-01T10:00:00Z", updated="2026-01-02T10:00:00Z",
        url="https://arxiv.org/abs/2601.01234", categories=["cs.AI"], primary_category="cs.AI",
        relevance_score=75, relevance_reasons=["agent memory"],
    )


def test_snapshot_round_trip(tmp_path: Path):
    path = save_snapshot([sample_item()], tmp_path / "data" / "research.json", query="all:agent")
    payload = load_snapshot(path)
    assert payload["count"] == 1
    assert payload["items"][0]["id"] == "2601.01234"


def test_dashboard_is_self_contained_and_escapes_markup(tmp_path: Path):
    snapshot = {"schema_version": 1, "generated_at": "2026-01-02T10:00:00Z", "query": "all:agent", "items": [sample_item().to_dict()]}
    output = render_dashboard(snapshot, tmp_path / "index.html")
    html = output.read_text(encoding="utf-8")
    assert "__SNAPSHOT__" not in html
    assert "\\u003ctitle\\u003e" in html
    assert "fetch(" not in html
    assert 'id="snapshot-data"' in html


def test_snapshot_rejects_count_mismatch_and_unsafe_url(tmp_path: Path):
    path = tmp_path / "bad.json"
    payload = {"schema_version": 1, "generated_at": "now", "query": "q", "count": 2, "items": [sample_item().to_dict()]}
    path.write_text(json.dumps(payload), encoding="utf-8")
    import pytest
    with pytest.raises(ValueError):
        load_snapshot(path)
    bad = sample_item().to_dict()
    bad["url"] = "javascript:alert(1)"
    with pytest.raises(ValueError):
        from optic_research_monitor.models import ResearchItem
        ResearchItem.from_dict(bad)


def test_dashboard_rejects_unsafe_direct_input(tmp_path: Path):
    import pytest
    from optic_research_monitor.models import ResearchItem
    bad = sample_item().to_dict()
    bad["url"] = "javascript:alert(1)"
    with pytest.raises(ValueError):
        render_dashboard({"items": [bad]}, tmp_path / "bad.html")


def test_research_url_cannot_embed_credentials():
    import pytest
    from optic_research_monitor.models import ResearchItem

    payload = sample_item().to_dict()
    payload["url"] = "https://user:password@example.org/paper"
    with pytest.raises(ValueError):
        ResearchItem.from_dict(payload)
