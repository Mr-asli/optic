"""Transactional SQLite memory store with schema versioning and bounded records."""
from __future__ import annotations

import json
from contextlib import closing
import sqlite3
import threading
from itertools import islice
from pathlib import Path
from typing import Iterable

from ..contracts import MemoryRecord, json_compatible
from ..errors import PersistenceError
from .consolidation import _merge_records


class SQLiteMemoryStore:
    """Durable local store. SQLite serializes writers across processes via BEGIN IMMEDIATE."""

    SCHEMA_VERSION = 1
    supports_atomic_merge = True

    def __init__(self, path: Path, *, max_records: int = 100_000,
                 max_total_chars: int = 250_000_000, busy_timeout_ms: int = 5_000) -> None:
        for name, value in (("max_records", max_records), ("max_total_chars", max_total_chars),
                            ("busy_timeout_ms", busy_timeout_ms)):
            if isinstance(value, bool) or not isinstance(value, int) or value < (0 if name == "busy_timeout_ms" else 1):
                raise ValueError(f"{name} is outside its valid range")
        self.path = Path(path)
        self.max_records, self.max_total_chars = max_records, max_total_chars
        self.busy_timeout_ms = busy_timeout_ms
        self._lock = threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with closing(self._connect()) as db, db:
                db.execute("PRAGMA journal_mode=WAL")
                db.execute("PRAGMA synchronous=FULL")
                db.execute("""CREATE TABLE IF NOT EXISTS optic_memory_meta (
                    key TEXT PRIMARY KEY, value TEXT NOT NULL)""")
                db.execute("""CREATE TABLE IF NOT EXISTS optic_memories (
                    record_id TEXT PRIMARY KEY, content TEXT NOT NULL, source TEXT NOT NULL,
                    created_at TEXT NOT NULL, tags_json TEXT NOT NULL, metadata_json TEXT NOT NULL,
                    content_digest TEXT NOT NULL)""")
                db.execute("CREATE INDEX IF NOT EXISTS idx_optic_memories_digest ON optic_memories(content_digest)")
                row = db.execute("SELECT value FROM optic_memory_meta WHERE key='schema_version'").fetchone()
                if row is None:
                    db.execute("INSERT INTO optic_memory_meta(key,value) VALUES('schema_version',?)", (str(self.SCHEMA_VERSION),))
                elif row[0] != str(self.SCHEMA_VERSION):
                    raise PersistenceError("unsupported SQLite memory schema; explicit migration is required")
        except (sqlite3.Error, OSError) as exc:
            raise PersistenceError("Could not initialize SQLite memory store safely") from exc

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=self.busy_timeout_ms / 1000, isolation_level="DEFERRED")
        db.execute(f"PRAGMA busy_timeout={self.busy_timeout_ms}")
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def _materialize(self, records: Iterable[MemoryRecord]) -> list[MemoryRecord]:
        items: list[MemoryRecord] = []
        chars = 0
        for record in records:
            if not isinstance(record, MemoryRecord):
                raise PersistenceError("memory store accepts MemoryRecord instances only")
            if len(items) >= self.max_records:
                raise PersistenceError("memory record count exceeds configured limit")
            chars += len(record.content)
            if chars > self.max_total_chars:
                raise PersistenceError("memory content exceeds configured character budget")
            items.append(record)
        if len({r.record_id for r in items}) != len(items):
            raise PersistenceError("memory record identifiers must be unique")
        return items

    @staticmethod
    def _row_to_record(row: tuple) -> MemoryRecord:
        try:
            tags, metadata = json.loads(row[4]), json.loads(row[5])
            if not isinstance(tags, list) or not isinstance(metadata, dict):
                raise ValueError("invalid tags or metadata shape")
            record = MemoryRecord(row[0], row[1], row[2], row[3], tuple(tags), metadata)
            if not isinstance(row[6], str) or record.content_digest != row[6]:
                raise ValueError("content digest does not match stored memory content")
            return record
        except (TypeError, ValueError, json.JSONDecodeError, RecursionError) as exc:
            raise PersistenceError("SQLite memory record failed integrity validation") from exc

    def load(self) -> list[MemoryRecord]:
        with self._lock:
            try:
                with closing(self._connect()) as db, db:
                    rows = db.execute("SELECT record_id,content,source,created_at,tags_json,metadata_json,content_digest FROM optic_memories ORDER BY rowid").fetchall()
                records = [self._row_to_record(row) for row in rows]
                self._materialize(records)
                return records
            except (sqlite3.Error, OSError) as exc:
                raise PersistenceError("Could not safely read SQLite memory store") from exc

    def save(self, records: Iterable[MemoryRecord]) -> None:
        items = self._materialize(records)
        with self._lock:
            try:
                with closing(self._connect()) as db, db:
                    db.execute("BEGIN IMMEDIATE")
                    db.execute("DELETE FROM optic_memories")
                    db.executemany("""INSERT INTO optic_memories
                        (record_id,content,source,created_at,tags_json,metadata_json,content_digest)
                        VALUES(?,?,?,?,?,?,?)""", [
                        (r.record_id, r.content, r.source, r.created_at,
                         json.dumps(list(r.tags), ensure_ascii=False, allow_nan=False),
                         json.dumps(json_compatible(r.metadata), ensure_ascii=False, allow_nan=False), r.content_digest)
                        for r in items
                    ])
                    db.commit()
            except (sqlite3.Error, TypeError, ValueError, OSError, RecursionError) as exc:
                raise PersistenceError("Could not atomically save SQLite memory store") from exc

    def merge(self, incoming: Iterable[MemoryRecord], *, max_incoming_records: int = 10_000) -> list[MemoryRecord]:
        """Merge and persist under one cross-process SQLite write transaction."""
        if isinstance(max_incoming_records, bool) or not isinstance(max_incoming_records, int) or max_incoming_records < 1:
            raise ValueError("max_incoming_records must be positive")
        batch = list(islice(iter(incoming), max_incoming_records + 1))
        if len(batch) > max_incoming_records:
            raise PersistenceError("incoming consolidation batch exceeds the configured limit")
        with self._lock:
            try:
                with closing(self._connect()) as db, db:
                    db.execute("BEGIN IMMEDIATE")
                    rows = db.execute("SELECT record_id,content,source,created_at,tags_json,metadata_json,content_digest FROM optic_memories ORDER BY rowid").fetchall()
                    current = [self._row_to_record(row) for row in rows]
                    merged = _merge_records(current, batch, max_incoming_records)
                    self._materialize(merged)
                    if merged != current:
                        db.execute("DELETE FROM optic_memories")
                        db.executemany("""INSERT INTO optic_memories
                            (record_id,content,source,created_at,tags_json,metadata_json,content_digest)
                            VALUES(?,?,?,?,?,?,?)""", [
                            (r.record_id, r.content, r.source, r.created_at,
                             json.dumps(list(r.tags), ensure_ascii=False, allow_nan=False),
                             json.dumps(json_compatible(r.metadata), ensure_ascii=False, allow_nan=False), r.content_digest)
                            for r in merged
                        ])
                    db.commit()
                    return merged
            except PersistenceError:
                raise
            except (sqlite3.Error, TypeError, ValueError, OSError, RecursionError) as exc:
                raise PersistenceError("Could not atomically consolidate SQLite memory store") from exc

    def integrity_check(self) -> bool:
        try:
            with closing(self._connect()) as db, db:
                rows = db.execute("PRAGMA integrity_check").fetchall()
            return rows == [("ok",)]
        except sqlite3.Error as exc:
            raise PersistenceError("SQLite integrity check failed to execute") from exc

    def import_legacy_json(self, records: Iterable[MemoryRecord], source_digest: str) -> bool:
        """Import one JSON-store snapshot once without deleting or rewriting the source file."""
        import re
        if not isinstance(source_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", source_digest):
            raise ValueError("source_digest must be a lowercase SHA-256 hex digest")
        incoming = self._materialize(records)
        with self._lock:
            try:
                with closing(self._connect()) as db, db:
                    db.execute("BEGIN IMMEDIATE")
                    marker = db.execute(
                        "SELECT value FROM optic_memory_meta WHERE key='legacy_json_sha256'"
                    ).fetchone()
                    if marker is not None and marker[0] == source_digest:
                        return False
                    rows = db.execute(
                        "SELECT record_id,content,source,created_at,tags_json,metadata_json,content_digest "
                        "FROM optic_memories ORDER BY rowid"
                    ).fetchall()
                    current = [self._row_to_record(row) for row in rows]
                    merged = _merge_records(current, incoming, max(1, len(incoming)))
                    self._materialize(merged)
                    db.execute("DELETE FROM optic_memories")
                    db.executemany(
                        """INSERT INTO optic_memories
                        (record_id,content,source,created_at,tags_json,metadata_json,content_digest)
                        VALUES(?,?,?,?,?,?,?)""",
                        [(r.record_id, r.content, r.source, r.created_at,
                          json.dumps(list(r.tags), ensure_ascii=False, allow_nan=False),
                          json.dumps(json_compatible(r.metadata), ensure_ascii=False, allow_nan=False),
                          r.content_digest) for r in merged],
                    )
                    db.execute(
                        "INSERT INTO optic_memory_meta(key,value) VALUES('legacy_json_sha256',?) "
                        "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (source_digest,)
                    )
                    db.commit()
                    return True
            except PersistenceError:
                raise
            except (sqlite3.Error, TypeError, ValueError, OSError, RecursionError) as exc:
                raise PersistenceError("Could not safely import legacy JSON memory") from exc
