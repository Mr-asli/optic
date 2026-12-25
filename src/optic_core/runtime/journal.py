"""Append-only SQLite audit journal for bounded agent execution (not replay)."""
from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from ..errors import PersistenceError

_ALLOWED_EVENTS = {"run_started", "planner_step", "tool_started", "tool_completed",
                   "tool_failed", "approval_required", "tool_rejected", "run_completed", "run_stopped"}


class SQLiteAgentJournal:
    """Durable, append-only execution events; never stores prompts, secrets, or tool arguments."""

    def __init__(self, path: Path, *, busy_timeout_ms: int = 5_000,
                 max_events_per_run: int = 1_000) -> None:
        for name, value, low, high in (("busy_timeout_ms", busy_timeout_ms, 0, 60_000),
                                       ("max_events_per_run", max_events_per_run, 1, 100_000)):
            if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
                raise ValueError(f"{name} is outside its valid range")
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.busy_timeout_ms, self.max_events_per_run = busy_timeout_ms, max_events_per_run
        with closing(self._connect()) as db, db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("""CREATE TABLE IF NOT EXISTS agent_events (
                run_id TEXT NOT NULL, sequence INTEGER NOT NULL, event_type TEXT NOT NULL,
                detail TEXT NOT NULL, created_at TEXT NOT NULL,
                PRIMARY KEY(run_id, sequence))""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_agent_events_created ON agent_events(created_at)")
            db.execute("CREATE TABLE IF NOT EXISTS agent_journal_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            row = db.execute("SELECT value FROM agent_journal_meta WHERE key='schema_version'").fetchone()
            if row is None:
                db.execute("INSERT INTO agent_journal_meta(key,value) VALUES('schema_version','1')")
            elif row[0] != "1":
                raise PersistenceError("unsupported agent journal schema; explicit migration is required")

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=self.busy_timeout_ms / 1000)
        db.execute(f"PRAGMA busy_timeout={self.busy_timeout_ms}")
        return db

    def append(self, run_id: str, sequence: int, event_type: str, detail: str) -> None:
        if not isinstance(run_id, str) or not run_id.strip() or len(run_id) > 128:
            raise ValueError("run_id must be non-empty and at most 128 characters")
        if isinstance(sequence, bool) or not isinstance(sequence, int) or not 1 <= sequence <= self.max_events_per_run:
            raise ValueError("event sequence is outside the configured limit")
        if not isinstance(event_type, str) or event_type not in _ALLOWED_EVENTS:
            raise ValueError("unsupported journal event type")
        if not isinstance(detail, str) or len(detail) > 2_000:
            raise ValueError("event detail must be bounded text")
        now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT event_type,detail FROM agent_events WHERE run_id=? AND sequence=?",
                             (run_id, sequence)).fetchone()
            if row is not None:
                if row != (event_type, detail):
                    raise PersistenceError("agent journal sequence conflict")
                return
            count = db.execute("SELECT COUNT(*) FROM agent_events WHERE run_id=?", (run_id,)).fetchone()[0]
            if count >= self.max_events_per_run:
                raise PersistenceError("agent journal run reached its event limit")
            db.execute("INSERT INTO agent_events VALUES(?,?,?,?,?)", (run_id, sequence, event_type, detail, now))
            db.commit()

    def list_events(self, run_id: str, *, limit: int = 1_000) -> list[dict[str, object]]:
        if not isinstance(run_id, str) or not run_id.strip() or len(run_id) > 128:
            raise ValueError("run_id must be non-empty and at most 128 characters")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1_000:
            raise ValueError("limit must be between 1 and 1000")
        with closing(self._connect()) as db, db:
            rows = db.execute("SELECT sequence,event_type,detail,created_at FROM agent_events WHERE run_id=? ORDER BY sequence LIMIT ?",
                              (run_id, limit)).fetchall()
        return [{"sequence": r[0], "event_type": r[1], "detail": r[2], "created_at": r[3]} for r in rows]
