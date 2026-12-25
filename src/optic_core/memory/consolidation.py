"""Validated, provenance-preserving consolidation into bounded atomic JSON storage."""
from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Iterable, Protocol

from ..contracts import MemoryRecord, json_compatible
from ..errors import PersistenceError


_MEMORY_RECORD_FIELDS = frozenset({
    "record_id", "content", "source", "created_at", "tags", "metadata",
})


def _memory_record_from_mapping(item: object) -> MemoryRecord:
    """Decode an untrusted JSON object using the MemoryRecord contract.

    Required fields and every optional field are validated before construction.
    This function is shared by the JSON reader and the legacy migration path so
    both import surfaces accept and reject the same payloads.
    """
    if not isinstance(item, dict):
        raise PersistenceError("memory record must be an object")

    fields: dict[str, object] = {}
    for key, value in item.items():
        if not isinstance(key, str):
            raise PersistenceError("memory record keys must be strings")
        fields[key] = value

    unknown = sorted(set(fields) - _MEMORY_RECORD_FIELDS)
    if unknown:
        raise PersistenceError(f"memory record contains unknown fields: {unknown!r}")

    def required_text(name: str) -> str:
        value = fields.get(name)
        if not isinstance(value, str) or not value.strip():
            raise PersistenceError(f"memory record field {name!r} must be non-empty text")
        return value

    record_id = required_text("record_id")
    content = required_text("content")
    source = required_text("source")

    tags_value = fields.get("tags", ())
    if not isinstance(tags_value, (list, tuple)):
        raise PersistenceError("memory record field 'tags' must be an array of non-empty strings")
    validated_tags: list[str] = []
    for tag in tags_value:
        if not isinstance(tag, str) or not tag.strip():
            raise PersistenceError("memory record field 'tags' must contain only non-empty strings")
        validated_tags.append(tag)

    metadata_value = fields.get("metadata", {})
    if not isinstance(metadata_value, Mapping):
        raise PersistenceError("memory record field 'metadata' must be an object")
    validated_metadata: dict[str, object] = {}
    for key, value in metadata_value.items():
        if not isinstance(key, str):
            raise PersistenceError("memory record metadata keys must be strings")
        validated_metadata[key] = value

    try:
        if "created_at" in fields:
            created_at_value = fields["created_at"]
            if not isinstance(created_at_value, str):
                raise PersistenceError("memory record field 'created_at' must be text")
            # The constructor validates nested JSON compatibility and detaches
            # the metadata from the input.
            return MemoryRecord(
                record_id=record_id, content=content, source=source,
                created_at=created_at_value, tags=tuple(validated_tags), metadata=validated_metadata,
            )
        return MemoryRecord(
            record_id=record_id, content=content, source=source,
            tags=tuple(validated_tags), metadata=validated_metadata,
        )
    except (TypeError, ValueError, RecursionError) as exc:
        raise PersistenceError(f"memory record fields are invalid: {exc}") from exc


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
            records: list[MemoryRecord] = []
            for item in payload["records"]:
                records.append(_memory_record_from_mapping(item))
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
        current = self.store.load()
        accepted = _merge_records(current, incoming, self.max_incoming_records)
        if accepted != current:
            self.store.save(accepted)
        return accepted


def _conflict(code: str, record_id: str, field: str, previous: object, incoming: object) -> PersistenceError:
    return PersistenceError(
        f"{code}: record_id={record_id!r}, field={field!r}, "
        f"previous={previous!r}, incoming={incoming!r}"
        + (" (different source)" if field == "source" else ""),
        code=code, record_id=record_id, field=field,
        previous=previous, incoming=incoming,
    )


def _user_metadata(metadata: object) -> dict:
    """Return user-authored metadata, excluding the reserved generated ledger."""
    value = json_compatible(metadata)
    if not isinstance(value, dict):
        raise PersistenceError("memory metadata must be an object")
    value.pop("duplicate_provenance", None)
    return value


def _provenance(metadata: object, *, record_id: str) -> list[dict]:
    value = json_compatible(metadata)
    if not isinstance(value, dict):
        raise PersistenceError("memory metadata must be an object")
    entries = value.get("duplicate_provenance", [])
    if not isinstance(entries, list):
        raise PersistenceError(f"stored duplicate provenance for {record_id!r} must be an array")
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("record_id"), str) or not entry["record_id"].strip():
            raise PersistenceError(f"stored duplicate provenance entry is invalid for {record_id!r}")
        if entry["record_id"] in seen:
            raise PersistenceError(f"duplicate provenance contains repeated identity {entry['record_id']!r}")
        seen.add(entry["record_id"])
    return entries


def _alias_payload(record: MemoryRecord) -> dict:
    return {
        "record_id": record.record_id,
        "source": record.source,
        "created_at": record.created_at,
        "tags": list(record.tags),
        "metadata": _user_metadata(record.metadata),
    }


def _record_fields(record: MemoryRecord) -> dict:
    return {
        "content": record.content,
        "source": record.source,
        "created_at": record.created_at,
        "tags": list(record.tags),
        "metadata": _user_metadata(record.metadata),
    }


def _merge_records(current: list[MemoryRecord], incoming: Iterable[MemoryRecord],
                   max_incoming_records: int) -> list[MemoryRecord]:
    """Pure deterministic consolidation with fail-closed identity semantics.

    ``duplicate_provenance`` is a reserved, engine-maintained ledger stored in
    the existing metadata JSON field for schema compatibility. It is excluded
    from user-metadata comparisons and replay payloads.
    """
    accepted = list(current)
    # Identity namespace includes canonical IDs and all generated aliases.
    identity_to_index: dict[str, int] = {}
    canonical_ids: set[str] = set()
    digest_to_index: dict[str, int] = {}

    for index, record in enumerate(accepted):
        if record.record_id in identity_to_index:
            owner_index = identity_to_index[record.record_id]
            owner = accepted[owner_index]
            raise _conflict("IDENTITY_COLLISION", record.record_id, "record_id",
                            {"record_id": owner.record_id, "role": "canonical-or-alias"},
                            {"record_id": record.record_id, "role": "canonical"})
        identity_to_index[record.record_id] = index
        canonical_ids.add(record.record_id)
        prior_digest = digest_to_index.get(record.content_digest)
        if prior_digest is None:
            digest_to_index[record.content_digest] = index
        entries = _provenance(record.metadata, record_id=record.record_id)
        for entry in entries:
            alias_id = entry["record_id"]
            prior = identity_to_index.get(alias_id)
            if alias_id == record.record_id:
                raise _conflict("IDENTITY_COLLISION", alias_id, "record_id",
                                {"record_id": record.record_id, "role": "canonical"},
                                {"record_id": alias_id, "role": "alias"})
            if prior is not None and prior != index:
                owner = accepted[prior]
                raise _conflict("IDENTITY_COLLISION", alias_id, "record_id",
                                {"record_id": owner.record_id, "role": "canonical-or-alias"},
                                {"record_id": record.record_id, "role": "alias"})
            if alias_id in canonical_ids:
                raise _conflict("IDENTITY_COLLISION", alias_id, "record_id",
                                {"record_id": alias_id, "role": "canonical"},
                                {"record_id": record.record_id, "role": "alias"})
            identity_to_index[alias_id] = index

    processed = 0
    for record in incoming:
        processed += 1
        if processed > max_incoming_records:
            raise PersistenceError("incoming consolidation batch exceeds the configured limit")
        if not isinstance(record, MemoryRecord):
            raise PersistenceError("consolidation accepts MemoryRecord instances only")

        existing_index = identity_to_index.get(record.record_id)
        if existing_index is not None:
            existing = accepted[existing_index]
            if existing.record_id == record.record_id:
                # A canonical identity must not be reinterpreted as an alias.
                if existing.content_digest != record.content_digest:
                    raise _conflict("METADATA_CONFLICT", record.record_id, "content",
                                    existing.content, record.content)
                old_fields, new_fields = _record_fields(existing), _record_fields(record)
                for field_name in ("source", "created_at", "tags", "metadata"):
                    if old_fields[field_name] != new_fields[field_name]:
                        raise _conflict("METADATA_CONFLICT", record.record_id, field_name,
                                        old_fields[field_name], new_fields[field_name])
                continue

            # A canonical record reusing an alias identity with different
            # content is an identity collision, not a provenance replay.
            if existing.content_digest != record.content_digest:
                raise _conflict("IDENTITY_COLLISION", record.record_id, "record_id",
                                existing.content_digest, record.content_digest)
            # Existing alias: compare its complete provenance payload.
            entries = _provenance(existing.metadata, record_id=existing.record_id)
            matching = next((entry for entry in entries if entry["record_id"] == record.record_id), None)
            if matching is None:
                raise _conflict("IDENTITY_COLLISION", record.record_id, "record_id",
                                "mapped identity without provenance", _alias_payload(record))
            expected = _alias_payload(record)
            if matching != expected:
                keys = ("source", "created_at", "tags", "metadata")
                field_name = next((key for key in keys if matching.get(key) != expected.get(key)), "provenance")
                raise _conflict("PROVENANCE_CONFLICT", record.record_id, field_name,
                                matching.get(field_name), expected.get(field_name))
            continue

        duplicate_index = digest_to_index.get(record.content_digest)
        if duplicate_index is not None:
            canonical = accepted[duplicate_index]
            entries = _provenance(canonical.metadata, record_id=canonical.record_id)
            # The global identity map was checked above, so this is a new alias.
            entries.append(_alias_payload(record))
            metadata = json_compatible(canonical.metadata)
            metadata["duplicate_provenance"] = entries
            accepted[duplicate_index] = MemoryRecord(
                canonical.record_id, canonical.content, canonical.source,
                canonical.created_at, canonical.tags, metadata,
            )
            identity_to_index[record.record_id] = duplicate_index
            continue

        index = len(accepted)
        accepted.append(record)
        identity_to_index[record.record_id] = index
        canonical_ids.add(record.record_id)
        digest_to_index[record.content_digest] = index

    return accepted
