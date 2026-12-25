"""Durable change detection for independently scheduled research monitoring runs."""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sqlite3
import time
from typing import Iterable
from itertools import islice

from .models import ResearchItem


@dataclass(frozen=True, slots=True)
class ChangeEvent:
    record_id: str
    source: str
    change_type: str
    version: int
    changed_fields: tuple[str, ...]
    observed_at: str

    def to_dict(self) -> dict:
        return {
            "record_id": self.record_id, "source": self.source,
            "change_type": self.change_type, "version": self.version,
            "changed_fields": list(self.changed_fields), "observed_at": self.observed_at,
        }


class ResearchChangeTracker:
    """Store source fingerprints and append-only change events in SQLite."""
    SCHEMA_VERSION = 1
    MAX_BATCH = 500

    def __init__(self, path: Path, *, timeout: float = 5.0) -> None:
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0 < timeout <= 60:
            raise ValueError("timeout must be greater than zero and at most 60 seconds")
        self.path = Path(path)
        self.timeout = float(timeout)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with closing(self._connect()) as db:
                db.execute("PRAGMA journal_mode=WAL")
                db.execute("PRAGMA synchronous=FULL")
                db.execute("CREATE TABLE IF NOT EXISTS monitor_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
                db.execute("""CREATE TABLE IF NOT EXISTS monitor_items(
                    record_id TEXT PRIMARY KEY, source TEXT NOT NULL, version INTEGER NOT NULL,
                    fingerprint TEXT NOT NULL, payload TEXT NOT NULL, first_seen REAL NOT NULL, last_seen REAL NOT NULL
                )""")
                db.execute("""CREATE TABLE IF NOT EXISTS monitor_events(
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT, record_id TEXT NOT NULL,
                    source TEXT NOT NULL, change_type TEXT NOT NULL, version INTEGER NOT NULL,
                    changed_fields TEXT NOT NULL, observed_at REAL NOT NULL
                )""")
                db.execute("CREATE INDEX IF NOT EXISTS idx_monitor_events_record ON monitor_events(record_id,event_id)")
                row = db.execute("SELECT value FROM monitor_meta WHERE key='schema_version'").fetchone()
                if row is None:
                    db.execute("INSERT INTO monitor_meta(key,value) VALUES('schema_version',?)", (str(self.SCHEMA_VERSION),))
                elif row[0] != str(self.SCHEMA_VERSION):
                    raise RuntimeError("unsupported monitor tracking schema; explicit migration required")
                db.commit()
        except sqlite3.Error as exc:
            raise RuntimeError("could not initialize research change tracker") from exc

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=self.timeout, isolation_level="DEFERRED")
        db.execute(f"PRAGMA busy_timeout={int(self.timeout * 1000)}")
        return db

    @staticmethod
    def _normalize(item: ResearchItem) -> dict:
        return {
            "id": item.id, "title": item.title.strip(), "summary": item.summary.strip(),
            "authors": sorted(set(item.authors)), "published": item.published,
            "updated": item.updated, "url": item.url, "categories": sorted(set(item.categories)),
            "primary_category": item.primary_category, "source": item.source,
        }

    def observe(self, items: Iterable[ResearchItem]) -> list[ChangeEvent]:
        batch = list(islice(iter(items), self.MAX_BATCH + 1))
        if len(batch) > self.MAX_BATCH:
            raise ValueError(f"monitor batch exceeds {self.MAX_BATCH} records")
        if any(not isinstance(item, ResearchItem) for item in batch):
            raise TypeError("change tracker accepts ResearchItem records only")
        ids = [item.id for item in batch]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate record IDs in a single monitoring batch")
        now = time.time()
        events: list[ChangeEvent] = []
        try:
            with closing(self._connect()) as db:
                db.execute("BEGIN IMMEDIATE")
                for item in batch:
                    normalized = self._normalize(item)
                    encoded = json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
                    digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
                    previous = db.execute("SELECT source,version,fingerprint,payload,first_seen FROM monitor_items WHERE record_id=?", (item.id,)).fetchone()
                    if previous is None:
                        change_type, version = "new", 1
                        changed_fields = tuple(sorted(normalized.keys()))
                        first_seen = now
                    else:
                        old_source, old_version, old_digest, old_payload, first_seen = previous
                        if old_source != item.source:
                            raise RuntimeError(f"monitor record ID {item.id!r} changed source identity")
                        if hashlib.sha256(old_payload.encode("utf-8")).hexdigest() != old_digest:
                            raise ValueError("stored research item payload failed fingerprint validation")
                        old_data = json.loads(old_payload)
                        if not isinstance(old_data, dict):
                            raise ValueError("stored research item payload has an invalid shape")
                        changed_fields = tuple(sorted(key for key in normalized if normalized[key] != old_data.get(key)))
                        if digest == old_digest:
                            change_type, version = "unchanged", int(old_version)
                        else:
                            change_type, version = "updated", int(old_version) + 1
                    db.execute("""INSERT INTO monitor_items(record_id,source,version,fingerprint,payload,first_seen,last_seen)
                        VALUES(?,?,?,?,?,?,?) ON CONFLICT(record_id) DO UPDATE SET
                        version=excluded.version,fingerprint=excluded.fingerprint,payload=excluded.payload,last_seen=excluded.last_seen""",
                        (item.id, item.source, version, digest, encoded, first_seen, now))
                    if change_type != "unchanged":
                        observed_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now))
                        db.execute("INSERT INTO monitor_events(record_id,source,change_type,version,changed_fields,observed_at) VALUES(?,?,?,?,?,?)",
                                   (item.id, item.source, change_type, version, json.dumps(changed_fields), now))
                        events.append(ChangeEvent(item.id, item.source, change_type, version, changed_fields, observed_at))
                db.commit()
            return events
        except (sqlite3.Error, OSError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise RuntimeError("research monitoring state could not be updated atomically") from exc

    def history(self, record_id: str, *, limit: int = 100) -> list[ChangeEvent]:
        if not isinstance(record_id, str) or not record_id.strip():
            raise ValueError("record_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1_000:
            raise ValueError("limit must be between 1 and 1000")
        try:
            with closing(self._connect()) as db:
                rows = db.execute("""SELECT source,change_type,version,changed_fields,observed_at
                    FROM monitor_events WHERE record_id=? ORDER BY event_id DESC LIMIT ?""", (record_id, limit)).fetchall()
            return [ChangeEvent(record_id, row[0], row[1], int(row[2]), tuple(json.loads(row[3])),
                                time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(row[4]))) for row in rows]
        except (sqlite3.Error, ValueError, TypeError, json.JSONDecodeError) as exc:
            raise RuntimeError("could not read research monitoring history") from exc


    def checkpoint(self) -> None:
        """Flush committed WAL pages before the database is copied or archived."""
        try:
            with closing(self._connect()) as db:
                result = db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
            if not result or int(result[0]) != 0:
                raise RuntimeError("research change database checkpoint is busy")
        except sqlite3.Error as exc:
            raise RuntimeError("could not checkpoint research change history") from exc

    def integrity_check(self) -> bool:
        try:
            with closing(self._connect()) as db:
                result = db.execute("PRAGMA integrity_check").fetchone()
            return bool(result and result[0] == "ok")
        except sqlite3.Error as exc:
            raise RuntimeError("could not check research tracker integrity") from exc
