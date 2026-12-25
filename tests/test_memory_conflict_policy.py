from __future__ import annotations

from contextlib import closing

import pytest

from optic_core.contracts import MemoryRecord, json_compatible
from optic_core.errors import PersistenceError
from optic_core.memory import Consolidator, JsonMemoryStore, SQLiteMemoryStore

STAMP = "2026-01-02T03:04:05+00:00"


def rec(record_id: str, *, content: str = "same evidence", source: str = "arxiv",
        created_at: str = STAMP, tags: tuple[str, ...] = (), metadata: dict | None = None) -> MemoryRecord:
    return MemoryRecord(record_id, content, source, created_at, tags, metadata or {})


def make_store(kind: str, path):
    return JsonMemoryStore(path) if kind == "json" else SQLiteMemoryStore(path)


@pytest.mark.parametrize("kind", ["json", "sqlite"])
def test_canonical_replay_is_idempotent_and_preserves_generated_provenance(tmp_path, kind, monkeypatch):
    store = make_store(kind, tmp_path / f"{kind}.db")
    primary = rec("primary", tags=("fact",), metadata={"origin": "user"})
    alias = rec("alias", source="crossref", tags=("paper",), metadata={"confidence": 0.8})
    consolidator = Consolidator(store)
    merged = consolidator.consolidate([primary, alias])
    before = json_compatible(merged[0].metadata)
    loaded_before = store.load()
    json_bytes_before = store.path.read_bytes() if kind == "json" else None
    monkeypatch.setattr(store, "save", lambda records: pytest.fail("idempotent replay must not write"))
    replay = consolidator.consolidate([primary])
    replay_alias = consolidator.consolidate([alias])
    assert len(replay) == len(replay_alias) == 1
    assert json_compatible(replay[0].metadata) == before
    assert json_compatible(replay_alias[0].metadata) == before
    assert replay == loaded_before
    assert replay_alias == loaded_before
    if kind == "json":
        assert store.path.read_bytes() == json_bytes_before


@pytest.mark.parametrize("kind", ["json", "sqlite"])
@pytest.mark.parametrize("field,value", [
    ("metadata", {"state": "new"}),
    ("tags", ("changed",)),
    ("created_at", "2026-02-03T04:05:06+00:00"),
])
def test_canonical_user_field_conflicts_fail_closed(tmp_path, kind, field, value):
    store = make_store(kind, tmp_path / f"{kind}-{field}.db")
    original = rec("canonical", tags=("stable",), metadata={"state": "old"})
    store.save([original])
    fields = {"metadata": {"state": "old"}, "tags": ("stable",), "created_at": STAMP}
    fields[field] = value
    incoming = rec("canonical", **fields)
    before = store.load()
    with pytest.raises(PersistenceError) as caught:
        Consolidator(store).consolidate([incoming])
    assert caught.value.code == "METADATA_CONFLICT"
    assert caught.value.record_id == "canonical"
    assert caught.value.field == field
    assert store.load() == before


@pytest.mark.parametrize("kind", ["json", "sqlite"])
@pytest.mark.parametrize("field,value", [
    ("metadata", {"note": "changed"}),
    ("tags", ("changed",)),
    ("created_at", "2026-02-03T04:05:06+00:00"),
])
def test_alias_replay_provenance_conflicts_fail_closed(tmp_path, kind, field, value):
    store = make_store(kind, tmp_path / f"alias-{kind}-{field}.db")
    primary = rec("primary")
    alias = rec("alias", source="crossref", tags=("paper",), metadata={"note": "old"})
    Consolidator(store).consolidate([primary, alias])
    incoming_fields = {"source": "crossref", "tags": ("paper",), "metadata": {"note": "old"}, "created_at": STAMP}
    incoming_fields[field] = value
    before = store.load()
    with pytest.raises(PersistenceError) as caught:
        Consolidator(store).consolidate([rec("alias", **incoming_fields)])
    assert caught.value.code == "PROVENANCE_CONFLICT"
    assert caught.value.record_id == "alias"
    assert caught.value.field == field
    assert store.load() == before


@pytest.mark.parametrize("kind", ["json", "sqlite"])
@pytest.mark.parametrize("order", [("A", "B"), ("B", "A")])
def test_canonical_alias_collision_both_orders(tmp_path, kind, order):
    store = make_store(kind, tmp_path / f"collision-{kind}-{order[0]}.db")
    canonical, alias = order
    first = rec(canonical, content="canonical payload", metadata={"duplicate_provenance": [{
        "record_id": alias, "source": "arxiv", "created_at": STAMP,
        "tags": [], "metadata": {},
    }]})
    second = rec(alias, content="different canonical payload")
    store.save([first, second])
    before = store.load()
    with pytest.raises(PersistenceError) as caught:
        Consolidator(store).consolidate([])
    assert caught.value.code == "IDENTITY_COLLISION"
    assert caught.value.record_id == alias
    assert store.load() == before


@pytest.mark.parametrize("kind", ["json", "sqlite"])
def test_one_alias_cannot_belong_to_two_canonical_records(tmp_path, kind):
    store = make_store(kind, tmp_path / f"two-alias-{kind}.db")
    a = rec("A", content="first", metadata={"duplicate_provenance": [{"record_id": "X"}]})
    b = rec("B", content="second", metadata={"duplicate_provenance": [{"record_id": "X"}]})
    store.save([a, b])
    before = store.load()
    with pytest.raises(PersistenceError) as caught:
        Consolidator(store).consolidate([])
    assert caught.value.code == "IDENTITY_COLLISION"
    assert caught.value.record_id == "X"
    assert store.load() == before


@pytest.mark.parametrize("kind", ["json", "sqlite"])
def test_alias_identical_replay_is_idempotent_but_changed_payload_conflicts(tmp_path, kind):
    store = make_store(kind, tmp_path / f"replay-{kind}.db")
    primary = rec("primary")
    alias = rec("alias", source="crossref", metadata={"source_ref": "doi:1"})
    consolidator = Consolidator(store)
    first = consolidator.consolidate([primary, alias])
    second = consolidator.consolidate([alias])
    assert json_compatible(first[0].metadata) == json_compatible(second[0].metadata)
    before = store.load()
    with pytest.raises(PersistenceError) as caught:
        consolidator.consolidate([rec("alias", source="crossref", metadata={"source_ref": "doi:2"})])
    assert caught.value.code == "PROVENANCE_CONFLICT"
    assert store.load() == before


def test_sqlite_legacy_import_rolls_back_identity_conflict(tmp_path):
    store = SQLiteMemoryStore(tmp_path / "import.sqlite3")
    original = rec("canonical", metadata={"duplicate_provenance": [{"record_id": "alias"}]})
    store.save([original])
    before = store.load()
    with pytest.raises(PersistenceError) as caught:
        store.import_legacy_json([rec("alias", content="not the same record")], "a" * 64)
    assert caught.value.code == "IDENTITY_COLLISION"
    assert store.load() == before
    with closing(store._connect()) as db:
        marker = db.execute("SELECT value FROM optic_memory_meta WHERE key='legacy_json_sha256'").fetchone()
    assert marker is None


def test_persistence_error_exposes_stable_diagnostic_fields(tmp_path):
    store = JsonMemoryStore(tmp_path / "diagnostic.json")
    store.save([rec("same", metadata={"x": 1})])
    with pytest.raises(PersistenceError) as caught:
        Consolidator(store).consolidate([rec("same", metadata={"x": 2})])
    error = caught.value
    assert (error.code, error.record_id, error.field) == ("METADATA_CONFLICT", "same", "metadata")
    assert error.previous == {"x": 1}
    assert error.incoming == {"x": 2}
