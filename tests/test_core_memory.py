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
