from __future__ import annotations

from contextlib import closing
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


def test_tracker_detects_tampered_persisted_payload_before_marking_unchanged(tmp_path):
    import sqlite3
    tracker = ResearchChangeTracker(tmp_path / "tampered.sqlite3")
    tracker.observe([_item()])
    with closing(sqlite3.connect(tracker.path)) as db, db:
        db.execute("UPDATE monitor_items SET payload='{}' WHERE record_id='W1'")
    with pytest.raises(RuntimeError, match="atomically"):
        tracker.observe([_item()])


def test_tracker_validates_timeout_batch_types_and_history_arguments(tmp_path):
    for timeout in (True, 0, 61, float("nan")):
        with pytest.raises(ValueError):
            ResearchChangeTracker(tmp_path / "bad.sqlite3", timeout=timeout)
    tracker = ResearchChangeTracker(tmp_path / "inputs.sqlite3")
    with pytest.raises(TypeError):
        tracker.observe(["bad"])
    with pytest.raises(ValueError):
        tracker.history(" ")
    with pytest.raises(ValueError):
        tracker.history("W1", limit=True)


def test_tracker_rejects_unsupported_schema_and_corrupt_history(tmp_path):
    import sqlite3
    path = tmp_path / "schema.sqlite3"
    tracker = ResearchChangeTracker(path)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("UPDATE monitor_meta SET value='99' WHERE key='schema_version'")
    with pytest.raises(RuntimeError, match="unsupported monitor tracking schema"):
        ResearchChangeTracker(path)
    path2 = tmp_path / "history.sqlite3"
    tracker = ResearchChangeTracker(path2)
    tracker.observe([_item()])
    with closing(sqlite3.connect(path2)) as db, db:
        db.execute("UPDATE monitor_events SET changed_fields='not-json'")
    with pytest.raises(RuntimeError, match="read research monitoring history"):
        tracker.history("W1")


def test_tracker_rejects_non_object_but_correctly_fingerprinted_stored_payload(tmp_path):
    import hashlib
    import sqlite3
    path = tmp_path / "shape.sqlite3"
    tracker = ResearchChangeTracker(path)
    tracker.observe([_item()])
    encoded = "[]"
    digest = hashlib.sha256(encoded.encode()).hexdigest()
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("UPDATE monitor_items SET payload=?,fingerprint=? WHERE record_id='W1'", (encoded, digest))
    with pytest.raises(RuntimeError, match="atomically"):
        tracker.observe([_item()])


def test_tracker_checkpoint_and_integrity_failure_paths(tmp_path, monkeypatch):
    tracker = ResearchChangeTracker(tmp_path / "check.sqlite3")
    class FakeConnection:
        def __enter__(self): return self
        def __exit__(self, *args): return None
        def close(self): pass
        def execute(self, query):
            class Cursor:
                def fetchone(self): return (1, 0, 0)
            return Cursor()
    monkeypatch.setattr(tracker, "_connect", lambda: FakeConnection())
    with pytest.raises(RuntimeError, match="checkpoint is busy"):
        tracker.checkpoint()
    assert tracker.integrity_check() is False
