"""Non-destructive migrations for legacy OPTIC memory stores."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from ..contracts import MemoryRecord
from ..errors import PersistenceError
from .consolidation import JsonMemoryStore
from .sqlite_store import SQLiteMemoryStore


def migrate_json_memory(source: Path, destination: SQLiteMemoryStore) -> int:
    """Import a bounded JSON snapshot into SQLite once per checksum; preserve the source file."""
    source = Path(source)
    destination_path = Path(destination.path)
    try:
        if source.resolve() == destination_path.resolve():
            raise PersistenceError("legacy JSON source and SQLite destination must be different files")
    except OSError as exc:
        raise PersistenceError("could not safely resolve memory migration paths") from exc
    if not source.exists():
        return 0
    legacy = JsonMemoryStore(source)
    try:
        with source.open("rb") as handle:
            raw = handle.read(legacy.max_file_bytes + 1)
        if len(raw) > legacy.max_file_bytes:
            raise PersistenceError("legacy memory file exceeds the configured size limit")
        payload = json.loads(raw.decode("utf-8"))
        if (not isinstance(payload, dict) or isinstance(payload.get("schema_version"), bool)
                or payload.get("schema_version") != legacy.SCHEMA_VERSION):
            raise PersistenceError("legacy memory file has an unsupported schema")
        raw_records = payload.get("records")
        if not isinstance(raw_records, list):
            raise PersistenceError("legacy memory file is missing its records array")
        records: list[MemoryRecord] = []
        for item in raw_records:
            if not isinstance(item, dict):
                raise PersistenceError("legacy memory record is not an object")
            tags = item.get("tags", ())
            if not isinstance(tags, (list, tuple)):
                raise PersistenceError("legacy memory tags are malformed")
            records.append(MemoryRecord(**{**item, "tags": tuple(tags)}))
        legacy._validate_limits(records)
        ids = [record.record_id for record in records]
        if len(ids) != len(set(ids)):
            raise PersistenceError("legacy memory contains duplicate record identifiers")
        digest = hashlib.sha256(raw).hexdigest()
    except PersistenceError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError, RecursionError) as exc:
        raise PersistenceError("legacy memory migration input is invalid") from exc
    changed = destination.import_legacy_json(records, digest)
    return len(records) if changed else 0
