"""Validated, provenance-preserving consolidation into bounded atomic JSON storage."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Iterable, Protocol

from ..contracts import MemoryRecord, json_compatible
from ..errors import PersistenceError


class MemoryStore(Protocol):
    def load(self) -> list[MemoryRecord]: ...
    def save(self, records: Iterable[MemoryRecord]) -> None: ...


class JsonMemoryStore:
    """Small local store with bounded reads/writes and atomic file replacement."""

    SCHEMA_VERSION = 1

    def __init__(self, path: Path, *, max_records: int = 10_000,
                 max_total_chars: int = 50_000_000, max_file_bytes: int = 50_000_000) -> None:
        for name, value in (("max_records", max_records), ("max_total_chars", max_total_chars),
                            ("max_file_bytes", max_file_bytes)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        self.path = Path(path)
        self.max_records = max_records
        self.max_total_chars = max_total_chars
        self.max_file_bytes = max_file_bytes

    def load(self) -> list[MemoryRecord]:
        if not self.path.exists():
            return []
        try:
            with self.path.open("rb") as handle:
                raw = handle.read(self.max_file_bytes + 1)
            if len(raw) > self.max_file_bytes:
                raise ValueError("memory file exceeds the configured size limit")
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("memory document must be an object")
            if isinstance(payload.get("schema_version"), bool) or payload.get("schema_version") != self.SCHEMA_VERSION or not isinstance(payload.get("records"), list):
                raise ValueError("unsupported memory schema")
            records = []
            for item in payload["records"]:
                if not isinstance(item, dict):
                    raise ValueError("each memory record must be an object")
                tags = item.get("tags", ())
                if not isinstance(tags, (list, tuple)):
                    raise ValueError("memory tags must be an array")
                records.append(MemoryRecord(**{**item, "tags": tuple(tags)}))
            self._validate_limits(records)
            ids = [record.record_id for record in records]
            if len(ids) != len(set(ids)):
                raise ValueError("duplicate memory record identifiers")
            return records
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError, RecursionError) as exc:
            raise PersistenceError(f"Could not safely load memory store: {exc}") from exc

    def _validate_limits(self, records: list[MemoryRecord]) -> None:
        if len(records) > self.max_records:
            raise PersistenceError("memory record count exceeds the configured limit")
        if sum(len(record.content) for record in records) > self.max_total_chars:
            raise PersistenceError("memory content exceeds the configured character budget")

    def save(self, records: Iterable[MemoryRecord]) -> None:
        materialized: list[MemoryRecord] = []
        total_chars = 0
        for record in records:
            if not isinstance(record, MemoryRecord):
                raise PersistenceError("memory store accepts MemoryRecord instances only")
            if len(materialized) >= self.max_records:
                raise PersistenceError("memory record count exceeds the configured limit")
            total_chars += len(record.content)
            if total_chars > self.max_total_chars:
                raise PersistenceError("memory content exceeds the configured character budget")
            materialized.append(record)
        self._validate_limits(materialized)
        ids = [record.record_id for record in materialized]
        if len(ids) != len(set(ids)):
            raise PersistenceError("memory record identifiers must be unique")
        temporary_name = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            payload = {"schema_version": self.SCHEMA_VERSION, "records": [
                {"record_id": r.record_id, "content": r.content, "source": r.source,
                 "created_at": r.created_at, "tags": list(r.tags), "metadata": json_compatible(r.metadata)}
                for r in materialized
            ]}
            encoded = (json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
            if len(encoded) > self.max_file_bytes:
                raise PersistenceError("serialized memory exceeds the configured file-size limit")
            with tempfile.NamedTemporaryFile("wb", dir=self.path.parent,
                                             prefix=f".{self.path.name}.", suffix=".tmp", delete=False) as handle:
                temporary_name = handle.name
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary_name, self.path)
        except PersistenceError:
            raise
        except (OSError, TypeError, ValueError, RecursionError) as exc:
            if temporary_name:
                try:
                    os.unlink(temporary_name)
                except OSError:
                    pass
            raise PersistenceError(f"Could not safely save memory store: {exc}") from exc


class Consolidator:
    """Promotes explicitly supplied records after deterministic deduplication."""

    def __init__(self, store: MemoryStore, *, max_incoming_records: int = 10_000) -> None:
        if isinstance(max_incoming_records, bool) or not isinstance(max_incoming_records, int) or max_incoming_records < 1:
            raise ValueError("max_incoming_records must be a positive integer")
        self.store = store
        self.max_incoming_records = max_incoming_records

    def consolidate(self, incoming: Iterable[MemoryRecord]) -> list[MemoryRecord]:
        atomic_merge = getattr(self.store, "merge", None)
        if getattr(self.store, "supports_atomic_merge", False) is True and callable(atomic_merge):
            return atomic_merge(incoming, max_incoming_records=self.max_incoming_records)
        accepted = _merge_records(self.store.load(), incoming, self.max_incoming_records)
        self.store.save(accepted)
        return accepted


def _merge_records(current: list[MemoryRecord], incoming: Iterable[MemoryRecord],
                   max_incoming_records: int) -> list[MemoryRecord]:
    """Pure deterministic consolidation shared by transactional stores."""
    accepted = list(current)
    id_to_index: dict[str, int] = {}
    digest_to_index: dict[str, int] = {}
    for index, record in enumerate(accepted):
        id_to_index[record.record_id] = index
        digest_to_index[record.content_digest] = index
        provenance = record.metadata.get("duplicate_provenance", ())
        if not isinstance(provenance, (list, tuple)):
            raise PersistenceError("stored duplicate provenance must be an array")
        for entry in provenance:
            if not hasattr(entry, "get"):
                raise PersistenceError("stored duplicate provenance entry is invalid")
            if not isinstance(entry.get("record_id"), str):
                raise PersistenceError("stored duplicate provenance entry is invalid")
            prior = id_to_index.get(entry["record_id"])
            if prior is not None and prior != index:
                raise PersistenceError("duplicate provenance record ID maps to multiple records")
            id_to_index[entry["record_id"]] = index
    processed = 0
    for record in incoming:
        processed += 1
        if processed > max_incoming_records:
            raise PersistenceError("incoming consolidation batch exceeds the configured limit")
        if not isinstance(record, MemoryRecord):
            raise PersistenceError("consolidation accepts MemoryRecord instances only")
        existing_id_index = id_to_index.get(record.record_id)
        if existing_id_index is not None:
            existing = accepted[existing_id_index]
            if existing.content_digest != record.content_digest:
                raise PersistenceError(f"record ID conflict: {record.record_id!r} already refers to different content")
            if existing.record_id == record.record_id:
                if existing.source != record.source:
                    raise PersistenceError(f"record ID conflict: {record.record_id!r} already refers to a different source")
            else:
                metadata = json_compatible(existing.metadata)
                provenance = metadata.get("duplicate_provenance", [])
                if not isinstance(provenance, list):
                    raise PersistenceError("stored duplicate provenance must be an array")
                matching = [entry for entry in provenance if isinstance(entry, dict) and entry.get("record_id") == record.record_id]
                if matching and matching[0].get("source") != record.source:
                    raise PersistenceError(f"record ID conflict: {record.record_id!r} already refers to a different source")
                if not matching:
                    provenance.append({"record_id": record.record_id, "source": record.source,
                        "created_at": record.created_at, "tags": list(record.tags), "metadata": json_compatible(record.metadata)})
                    metadata["duplicate_provenance"] = provenance
                    accepted[existing_id_index] = MemoryRecord(existing.record_id, existing.content, existing.source,
                        existing.created_at, existing.tags, metadata)
            continue
        duplicate_index = digest_to_index.get(record.content_digest)
        if duplicate_index is not None:
            canonical = accepted[duplicate_index]
            metadata = json_compatible(canonical.metadata)
            provenance = metadata.get("duplicate_provenance", [])
            if not isinstance(provenance, list):
                raise PersistenceError("stored duplicate provenance must be an array")
            matching = [entry for entry in provenance if isinstance(entry, dict) and entry.get("record_id") == record.record_id]
            if matching:
                if matching[0].get("source") != record.source:
                    raise PersistenceError(f"record ID conflict: {record.record_id!r} already refers to a different source")
            else:
                provenance.append({"record_id": record.record_id, "source": record.source,
                    "created_at": record.created_at, "tags": list(record.tags), "metadata": json_compatible(record.metadata)})
            metadata["duplicate_provenance"] = provenance
            accepted[duplicate_index] = MemoryRecord(canonical.record_id, canonical.content, canonical.source,
                canonical.created_at, canonical.tags, metadata)
            id_to_index[record.record_id] = duplicate_index
            continue
        index = len(accepted)
        accepted.append(record)
        id_to_index[record.record_id] = index
        digest_to_index[record.content_digest] = index
    return accepted
