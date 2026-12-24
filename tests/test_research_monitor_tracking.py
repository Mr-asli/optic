from __future__ import annotations

import pytest
from dataclasses import replace

from optic_research_monitor.models import ResearchItem
from optic_research_monitor.tracking import ResearchChangeTracker


def _item(*, title="Paper title", summary="Abstract", updated="2026-01-01"):
    return ResearchItem(id="W1", title=title, summary=summary, authors=["A Author"],
                        published="2025-01-01", updated=updated, url="https://example.org/paper",
                        categories=["Cognition"], source="OpenAlex")


def test_tracker_detects_new_unchanged_and_updated_records(tmp_path):
    tracker = ResearchChangeTracker(tmp_path / "monitor.sqlite3")
    new = tracker.observe([_item()])
    assert len(new) == 1 and new[0].change_type == "new" and new[0].version == 1
    assert tracker.observe([_item()]) == []
    changed = tracker.observe([_item(summary="Updated abstract", updated="2026-02-01")])
    assert changed[0].change_type == "updated"
    assert changed[0].version == 2
    assert set(changed[0].changed_fields) == {"summary", "updated"}
    assert [event.version for event in tracker.history("W1")] == [2, 1]
    tracker.checkpoint()
    assert tracker.integrity_check()


def test_tracker_rejects_duplicate_ids_and_source_identity_changes(tmp_path):
    tracker = ResearchChangeTracker(tmp_path / "monitor.sqlite3")
    with pytest.raises(ValueError, match="duplicate"):
        tracker.observe([_item(), _item()])
    tracker.observe([_item()])
    moved = replace(_item(), source="Crossref")
    with pytest.raises(RuntimeError, match="source identity"):
        tracker.observe([moved])


def test_tracker_limits_history_and_batch_size(tmp_path):
    tracker = ResearchChangeTracker(tmp_path / "monitor.sqlite3")
    with pytest.raises(ValueError, match="batch"):
        tracker.observe([_item() for _ in range(501)])
    with pytest.raises(ValueError, match="limit"):
        tracker.history("W1", limit=0)
