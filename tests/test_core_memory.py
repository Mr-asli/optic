from contextlib import closing
import pytest

from optic_core.contracts import MemoryRecord
from optic_core.errors import PersistenceError
from optic_core.memory import Consolidator, DreamingEngine, JsonMemoryStore, WakeMemory


def record(identifier, content, tags=()):
    return MemoryRecord(identifier, content, "unit-test", tags=tuple(tags))


def test_wake_memory_enforces_item_and_character_budgets():
    wake = WakeMemory(max_items=2, max_chars=5)
    wake.add(record("1", "abc"))
    wake.add(record("2", "de"))
    assert [item.record_id for item in wake.snapshot()] == ["1", "2"]
    wake.add(record("3", "f"))
    assert [item.record_id for item in wake.snapshot()] == ["2", "3"]
    with pytest.raises(ValueError):
        wake.add(record("large", "123456"))


def test_consolidation_is_idempotent_and_preserves_provenance(tmp_path):
    store = JsonMemoryStore(tmp_path / "memory.json")
    consolidator = Consolidator(store)
    first = record("r1", "Evidence from source A", ["memory"])
    duplicate_content = record("r2", " evidence FROM source A ", ["other"])
    assert len(consolidator.consolidate([first, duplicate_content])) == 1
    assert len(consolidator.consolidate([first])) == 1
    loaded = store.load()
    assert loaded[0].source == "unit-test"
    assert loaded[0].tags == ("memory",)


def test_memory_store_rejects_duplicate_ids_and_corrupt_json(tmp_path):
    store = JsonMemoryStore(tmp_path / "memory.json")
    item = record("same", "content")
    with pytest.raises(PersistenceError):
        store.save([item, item])
    store.path.write_text("{broken", encoding="utf-8")
    with pytest.raises(PersistenceError):
        store.load()


def test_dreaming_only_emits_unverified_candidates():
    engine = DreamingEngine(max_proposals=2)
    proposals = engine.propose([record("a", "A", ["memory"]), record("b", "B", ["memory", "reasoning"])])
    assert len(proposals) == 1
    assert proposals[0].status == "candidate"
    assert "human review" in proposals[0].rationale


def test_consolidation_keeps_duplicate_source_provenance(tmp_path):
    store = JsonMemoryStore(tmp_path / "memory.json")
    consolidator = Consolidator(store)
    first = record("r1", "Shared evidence", ["memory"])
    second = MemoryRecord("r2", " shared EVIDENCE ", "crossref", tags=("reasoning",))
    result = consolidator.consolidate([first, second])
    assert len(result) == 1
    provenance = result[0].metadata["duplicate_provenance"]
    assert provenance[0]["record_id"] == "r2"
    assert provenance[0]["source"] == "crossref"


def test_consolidation_rejects_same_id_with_different_content(tmp_path):
    store = JsonMemoryStore(tmp_path / "memory.json")
    consolidator = Consolidator(store)
    consolidator.consolidate([record("stable-id", "original")])
    with pytest.raises(PersistenceError):
        consolidator.consolidate([record("stable-id", "different content")])
    assert store.load()[0].content == "original"


def test_memory_store_enforces_persistent_limits(tmp_path):
    store = JsonMemoryStore(tmp_path / "limited.json", max_records=1, max_total_chars=5, max_file_bytes=500)
    store.save([record("one", "12345")])
    with pytest.raises(PersistenceError):
        store.save([record("one", "12345"), record("two", "x")])
    with pytest.raises(PersistenceError):
        store.save([record("large", "123456")])
    assert len(store.load()) == 1


def test_memory_store_bounds_generator_consumption(tmp_path):
    store = JsonMemoryStore(tmp_path / "bounded.json", max_records=2)
    consumed = []

    def records():
        for index in range(10):
            consumed.append(index)
            yield record(str(index), "x")

    with pytest.raises(PersistenceError):
        store.save(records())
    assert len(consumed) == 3
    assert not store.path.exists()


def test_dreaming_rejects_unbounded_input():
    engine = DreamingEngine(max_records=2)
    with pytest.raises(ValueError):
        engine.propose([record("1", "one"), record("2", "two"), record("3", "three")])


def test_consolidation_rejects_same_id_from_conflicting_source(tmp_path):
    store = JsonMemoryStore(tmp_path / "memory.json")
    consolidator = Consolidator(store)
    consolidator.consolidate([MemoryRecord("shared", "same content", "arxiv")])
    with pytest.raises(PersistenceError):
        consolidator.consolidate([MemoryRecord("shared", "same content", "crossref")])


def test_duplicate_provenance_is_idempotent_across_consolidation_runs(tmp_path):
    store = JsonMemoryStore(tmp_path / "memory.json")
    consolidator = Consolidator(store)
    primary = MemoryRecord("primary", "same statement", "arxiv")
    secondary = MemoryRecord("secondary", "same statement", "crossref")
    consolidator.consolidate([primary, secondary])
    consolidator.consolidate([secondary])
    loaded = store.load()
    assert len(loaded) == 1
    assert len(loaded[0].metadata["duplicate_provenance"]) == 1


def test_legacy_memory_migration_rejects_source_destination_alias_without_modification(tmp_path):
    import json
    from optic_core.memory.migrations import migrate_json_memory

    source = tmp_path / "legacy.json"
    original = json.dumps({"schema_version": 1, "records": []})
    source.write_text(original, encoding="utf-8")

    class Destination:
        path = source

    with pytest.raises(PersistenceError, match="must be different files"):
        migrate_json_memory(source, Destination())
    assert source.read_text(encoding="utf-8") == original


def test_json_memory_store_rejects_bad_schema_tags_and_oversized_files(tmp_path):
    import json
    store = JsonMemoryStore(tmp_path / "bad.json", max_file_bytes=128)
    store.path.write_text(json.dumps({"schema_version": 2, "records": []}), encoding="utf-8")
    with pytest.raises(PersistenceError):
        store.load()
    store.path.write_text(json.dumps({"schema_version": 1, "records": [{"record_id": "x", "content": "x", "source": "s", "tags": "bad"}]}), encoding="utf-8")
    with pytest.raises(PersistenceError):
        store.load()
    store.path.write_text("x" * 129, encoding="utf-8")
    with pytest.raises(PersistenceError):
        store.load()
    with pytest.raises(ValueError):
        JsonMemoryStore(tmp_path / "x", max_records=True)


def test_json_memory_save_is_atomic_and_cleans_temporary_files_on_failure(tmp_path, monkeypatch):
    store = JsonMemoryStore(tmp_path / "atomic.json")
    store.save([record("old", "original")])
    def fail_replace(source, target):
        raise OSError("replace failed")
    monkeypatch.setattr("optic_core.memory.consolidation.os.replace", fail_replace)
    with pytest.raises(PersistenceError, match="save memory store"):
        store.save([record("new", "replacement")])
    assert store.load()[0].record_id == "old"
    assert not list(tmp_path.glob("*.tmp"))


def test_consolidation_validates_store_and_input_contracts(tmp_path):
    with pytest.raises(ValueError):
        Consolidator(JsonMemoryStore(tmp_path / "x"), max_incoming_records=True)
    class SimpleStore:
        def __init__(self): self.records = []
        def load(self): return list(self.records)
        def save(self, records): self.records = list(records)
    store = SimpleStore()
    consolidator = Consolidator(store, max_incoming_records=1)
    with pytest.raises(PersistenceError, match="limit"):
        consolidator.consolidate([record("1", "a"), record("2", "b")])
    with pytest.raises(PersistenceError, match="instances only"):
        consolidator.consolidate(["not a record"])


def test_lexical_retriever_validates_inputs_and_semantic_embedder_shapes():
    from optic_core.memory.retrieval import LexicalMemoryIndex, HybridMemoryRetriever
    item = record("r", "memory reasoning")
    for records in ("bad", ["not record"], [item, item]):
        with pytest.raises(ValueError):
            LexicalMemoryIndex(records)
    index = LexicalMemoryIndex([item])
    for query, kwargs in (("", {}), ("ok", {"limit": 0}), ("ok", {"min_score": True}), ("ok", {"min_score": float("inf")})):
        with pytest.raises(ValueError):
            index.search(query, **kwargs)
    assert index.search("!!!") == []
    class BadBatch:
        def embed(self, texts): return [[1.0]]
    with pytest.raises(ValueError, match="vector batch"):
        HybridMemoryRetriever([item], BadBatch()).search("memory")
    class BadDimensions:
        def embed(self, texts): return [[1.0], [1.0, 2.0]]
    with pytest.raises(ValueError, match="inconsistent"):
        HybridMemoryRetriever([item], BadDimensions()).search("memory")
    class BadNumber:
        def embed(self, texts): return [[float("nan")], [1.0]]
    with pytest.raises(ValueError, match="finite"):
        HybridMemoryRetriever([item], BadNumber()).search("memory")


def test_memory_migration_handles_missing_invalid_and_duplicate_sources(tmp_path):
    import json
    from optic_core.memory import SQLiteMemoryStore
    from optic_core.memory.migrations import migrate_json_memory
    destination = SQLiteMemoryStore(tmp_path / "destination.sqlite3")
    assert migrate_json_memory(tmp_path / "missing.json", destination) == 0
    source = tmp_path / "legacy.json"
    source.write_text(json.dumps({"schema_version": 99, "records": []}), encoding="utf-8")
    with pytest.raises(PersistenceError, match="unsupported schema"):
        migrate_json_memory(source, destination)
    source.write_text(json.dumps({"schema_version": 1, "records": [{"record_id": "x", "content": "a", "source": "s", "tags": []}, {"record_id": "x", "content": "b", "source": "s", "tags": []}]}), encoding="utf-8")
    with pytest.raises(PersistenceError, match="duplicate"):
        migrate_json_memory(source, destination)


def test_sqlite_memory_store_detects_content_digest_corruption(tmp_path):
    import sqlite3
    from optic_core.memory import SQLiteMemoryStore
    store = SQLiteMemoryStore(tmp_path / "integrity.sqlite3")
    store.save([record("stable", "original content")])
    with closing(sqlite3.connect(store.path)) as db, db:
        db.execute("UPDATE optic_memories SET content='tampered content' WHERE record_id='stable'")
    with pytest.raises(PersistenceError, match="integrity validation"):
        store.load()


def test_sqlite_memory_store_validates_limits_schema_and_import_markers(tmp_path):
    import hashlib
    import sqlite3
    from optic_core.memory import SQLiteMemoryStore
    for kwargs in ({"max_records": True}, {"max_total_chars": 0}, {"busy_timeout_ms": -1}):
        with pytest.raises(ValueError):
            SQLiteMemoryStore(tmp_path / "bad.sqlite3", **kwargs)
    store = SQLiteMemoryStore(tmp_path / "legacy.sqlite3")
    with pytest.raises(ValueError, match="SHA-256"):
        store.import_legacy_json([], "not-a-digest")
    digest = hashlib.sha256(b"legacy").hexdigest()
    assert store.import_legacy_json([record("legacy", "from JSON")], digest) is True
    assert store.import_legacy_json([record("legacy", "from JSON")], digest) is False
    assert store.load()[0].record_id == "legacy"
    assert store.integrity_check() is True
    with closing(sqlite3.connect(store.path)) as db, db:
        db.execute("UPDATE optic_memory_meta SET value='999' WHERE key='schema_version'")
    with pytest.raises(PersistenceError, match="unsupported SQLite memory schema"):
        SQLiteMemoryStore(store.path)


def test_sqlite_memory_store_rejects_malformed_persisted_metadata(tmp_path):
    import sqlite3
    from optic_core.memory import SQLiteMemoryStore
    store = SQLiteMemoryStore(tmp_path / "malformed.sqlite3")
    store.save([record("r", "content")])
    with closing(sqlite3.connect(store.path)) as db, db:
        db.execute("UPDATE optic_memories SET tags_json='{}' WHERE record_id='r'")
    with pytest.raises(PersistenceError, match="integrity validation"):
        store.load()


def test_sqlite_memory_store_rejects_bad_batches_and_corrupt_json_shapes(tmp_path):
    import sqlite3
    from optic_core.memory import SQLiteMemoryStore
    store = SQLiteMemoryStore(tmp_path / "batches.sqlite3", max_records=1, max_total_chars=10)
    for records in (["bad"], [record("a", "123456"), record("b", "123456")], [record("a", "12345678901")], [record("a", "x"), record("a", "x")]):
        with pytest.raises(PersistenceError):
            store.save(records)
    store.save([record("a", "ok")])
    with closing(sqlite3.connect(store.path)) as db, db:
        db.execute("UPDATE optic_memories SET tags_json='{}' WHERE record_id='a'")
    with pytest.raises(PersistenceError, match="integrity validation"):
        store.load()


def test_sqlite_memory_store_merge_limits_integrity_and_import_conflicts(tmp_path, monkeypatch):
    from optic_core.memory import SQLiteMemoryStore
    store = SQLiteMemoryStore(tmp_path / "merge.sqlite3")
    with pytest.raises(ValueError):
        store.merge([], max_incoming_records=True)
    with pytest.raises(PersistenceError, match="batch exceeds"):
        store.merge([record(str(i), "x") for i in range(3)], max_incoming_records=2)
    store.save([MemoryRecord("stable", "content", "source-a")])
    with pytest.raises(PersistenceError, match="different source"):
        store.merge([MemoryRecord("stable", "content", "source-b")])
    assert store.integrity_check() is True
    class BadConnection:
        def __enter__(self): return self
        def __exit__(self, *args): return None
        def close(self): pass
        def execute(self, query): raise sqlite3.DatabaseError("failed")
    import sqlite3
    monkeypatch.setattr(store, "_connect", lambda: BadConnection())
    with pytest.raises(PersistenceError, match="integrity check failed"):
        store.integrity_check()


def test_sqlite_memory_store_legacy_import_rejects_invalid_batches_and_conflicts(tmp_path):
    import hashlib
    from optic_core.memory import SQLiteMemoryStore
    store = SQLiteMemoryStore(tmp_path / "legacy-conflict.sqlite3")
    digest = hashlib.sha256(b"snapshot").hexdigest()
    with pytest.raises(PersistenceError):
        store.import_legacy_json(["bad"], digest)
    store.save([MemoryRecord("same", "old", "A")])
    with pytest.raises(PersistenceError, match="different source"):
        store.import_legacy_json([MemoryRecord("same", "old", "B")], digest)
    assert store.load()[0].source == "A"


def test_json_memory_store_rejects_all_malformed_payload_shapes_and_limits(tmp_path):
    import json
    store = JsonMemoryStore(tmp_path / "malformed.json", max_records=1, max_total_chars=5)
    payloads = ([], {"schema_version": 1, "records": [None]},
                {"schema_version": 1, "records": [{"record_id": "a", "content": "x", "source": "s", "tags": "bad"}]},
                {"schema_version": 1, "records": [record("a", "x").__dict__ if hasattr(record("a", "x"), "__dict__") else {"record_id": "a", "content": "x", "source": "s", "tags": [], "created_at": "2026-01-01T00:00:00+00:00", "metadata": {}},
                                                       {"record_id": "a", "content": "x", "source": "s", "tags": [], "created_at": "2026-01-01T00:00:00+00:00", "metadata": {}}]})
    for payload in payloads:
        store.path.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(PersistenceError):
            store.load()
    store.path.write_text(json.dumps({"schema_version": 1, "records": [
        {"record_id": "a", "content": "123", "source": "s", "tags": [], "created_at": "2026-01-01T00:00:00+00:00", "metadata": {}},
        {"record_id": "b", "content": "456", "source": "s", "tags": [], "created_at": "2026-01-01T00:00:00+00:00", "metadata": {}}]}), encoding="utf-8")
    with pytest.raises(PersistenceError, match="record count"):
        store.load()


def test_json_memory_save_enforces_serialized_size_and_unlink_failure(tmp_path, monkeypatch):
    import optic_core.memory.consolidation as module
    store = JsonMemoryStore(tmp_path / "small.json", max_file_bytes=128)
    with pytest.raises(PersistenceError, match="file-size limit"):
        store.save([record("a", "x" * 100)])
    store = JsonMemoryStore(tmp_path / "atomic.json")
    store.save([record("old", "original")])
    def fail_replace(source, target): raise OSError("replace failed")
    def fail_unlink(path): raise OSError("unlink failed")
    monkeypatch.setattr(module.os, "replace", fail_replace)
    monkeypatch.setattr(module.os, "unlink", fail_unlink)
    with pytest.raises(PersistenceError, match="Could not safely save"):
        store.save([record("new", "replacement")])
    assert store.load()[0].record_id == "old"


def test_consolidation_rejects_corrupt_provenance_and_conflicting_aliases():
    from optic_core.memory.consolidation import _merge_records
    base = MemoryRecord("canonical", "same content", "source", metadata={"duplicate_provenance": ["bad"]})
    with pytest.raises(PersistenceError, match="entry is invalid"):
        _merge_records([base], [], 10)
    bad_id = MemoryRecord("canonical", "same content", "source", metadata={"duplicate_provenance": [{"record_id": 5}]})
    with pytest.raises(PersistenceError, match="entry is invalid"):
        _merge_records([bad_id], [], 10)
    first = MemoryRecord("first", "first content", "source-a", metadata={"duplicate_provenance": [{"record_id": "alias", "source": "source-b"}]})
    second = MemoryRecord("second", "second content", "source-b", metadata={"duplicate_provenance": [{"record_id": "alias", "source": "source-c"}]})
    with pytest.raises(PersistenceError) as collision:
        _merge_records([first, second], [], 10)
    assert collision.value.code == "IDENTITY_COLLISION"
    canonical = MemoryRecord("canonical", "shared", "source-a")
    alias = MemoryRecord("alias", "shared", "source-b")
    merged = _merge_records([canonical], [alias], 10)
    assert len(merged) == 1 and merged[0].metadata["duplicate_provenance"][0]["record_id"] == "alias"
    conflicting_alias = MemoryRecord("alias", "shared", "other-source")
    with pytest.raises(PersistenceError, match="different source"):
        _merge_records(merged, [conflicting_alias], 10)


def test_memory_migration_rejects_malformed_files_and_same_path(tmp_path):
    import json
    from optic_core.memory import SQLiteMemoryStore
    from optic_core.memory.migrations import migrate_json_memory
    destination = SQLiteMemoryStore(tmp_path / "target.sqlite3")
    source = tmp_path / "source.json"
    for payload in ([], {"schema_version": 1}, {"schema_version": 1, "records": [None]},
                    {"schema_version": 1, "records": [{"record_id": "x", "content": "x", "source": "s", "tags": "bad"}]}):
        source.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(PersistenceError):
            migrate_json_memory(source, destination)
    source.write_text(json.dumps({"schema_version": 1, "records": [
        {"record_id": "x", "content": "x", "source": "s", "tags": [], "created_at": "2026-01-01T00:00:00+00:00", "metadata": {}},
        {"record_id": "x", "content": "x", "source": "s", "tags": [], "created_at": "2026-01-01T00:00:00+00:00", "metadata": {}}]}), encoding="utf-8")
    with pytest.raises(PersistenceError, match="duplicate"):
        migrate_json_memory(source, destination)
    with pytest.raises(PersistenceError, match="different files"):
        migrate_json_memory(destination.path, destination)
