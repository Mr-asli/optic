from __future__ import annotations

import json

import pytest

from optic_core.errors import PersistenceError
from optic_core.memory import JsonMemoryStore, SQLiteMemoryStore
from optic_core.memory.migrations import migrate_json_memory


def _write_legacy_json(path, record: dict) -> None:
    path.write_text(
        json.dumps({"schema_version": 1, "records": [record]}),
        encoding="utf-8",
    )


def test_json_and_migration_apply_identical_defaults(tmp_path):
    source = tmp_path / "legacy.json"
    _write_legacy_json(source, {"record_id": "r1", "content": "remember", "source": "test"})

    json_records = JsonMemoryStore(source).load()
    destination = SQLiteMemoryStore(tmp_path / "memory.sqlite3")
    assert migrate_json_memory(source, destination) == 1
    migrated = destination.load()

    assert len(json_records) == len(migrated) == 1
    assert json_records[0].record_id == migrated[0].record_id == "r1"
    assert json_records[0].content == migrated[0].content == "remember"
    assert json_records[0].source == migrated[0].source == "test"
    assert json_records[0].tags == migrated[0].tags == ()
    assert dict(json_records[0].metadata) == dict(migrated[0].metadata) == {}
    assert isinstance(json_records[0].created_at, str)
    assert isinstance(migrated[0].created_at, str)


@pytest.mark.parametrize(
    "invalid_field,invalid_value",
    [
        ("record_id", ""),
        ("content", 7),
        ("source", None),
        ("created_at", 123),
        ("tags", "not-an-array"),
        ("tags", ["ok", 4]),
        ("metadata", []),
        ("unexpected", "not-allowed"),
    ],
)
def test_json_and_migration_reject_the_same_invalid_record(tmp_path, invalid_field, invalid_value):
    record = {"record_id": "r1", "content": "remember", "source": "test"}
    record[invalid_field] = invalid_value
    source = tmp_path / f"invalid-{invalid_field}.json"
    _write_legacy_json(source, record)

    with pytest.raises(PersistenceError):
        JsonMemoryStore(source).load()

    destination = SQLiteMemoryStore(tmp_path / f"invalid-{invalid_field}.sqlite3")
    with pytest.raises(PersistenceError):
        migrate_json_memory(source, destination)
    assert destination.load() == []


def test_json_loader_rejects_non_object_metadata_and_unknown_keys(tmp_path):
    for index, record in enumerate(
        (
            {"record_id": "r1", "content": "text", "source": "test", "metadata": []},
            {"record_id": "r1", "content": "text", "source": "test", "extra": True},
        )
    ):
        source = tmp_path / f"bad-{index}.json"
        _write_legacy_json(source, record)
        with pytest.raises(PersistenceError):
            JsonMemoryStore(source).load()
