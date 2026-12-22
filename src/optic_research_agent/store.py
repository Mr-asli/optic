"""Independent SQLite repository for research evidence and human decisions."""
from __future__ import annotations

import json
from contextlib import closing
import sqlite3
from pathlib import Path
from .models import Assessment


class ResearchStore:
    SCHEMA_VERSION = 1

    def __init__(self, path: Path, *, busy_timeout_ms: int = 5_000) -> None:
        if isinstance(busy_timeout_ms, bool) or not isinstance(busy_timeout_ms, int) or not 0 <= busy_timeout_ms <= 60_000:
            raise ValueError("busy_timeout_ms must be between 0 and 60000")
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.busy_timeout_ms = busy_timeout_ms
        with closing(self._connect()) as db, db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("CREATE TABLE IF NOT EXISTS research_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            db.execute("""CREATE TABLE IF NOT EXISTS research_items (
                item_id TEXT PRIMARY KEY, payload TEXT NOT NULL, assessment TEXT NOT NULL,
                status TEXT NOT NULL, updated_at TEXT NOT NULL)""")
            row = db.execute("SELECT value FROM research_meta WHERE key='schema_version'").fetchone()
            if row is None:
                db.execute("INSERT INTO research_meta(key,value) VALUES('schema_version',?)", (str(self.SCHEMA_VERSION),))
            elif row[0] != str(self.SCHEMA_VERSION):
                raise RuntimeError("unsupported research database schema; explicit migration required")

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=self.busy_timeout_ms / 1000)
        db.execute(f"PRAGMA busy_timeout={self.busy_timeout_ms}")
        return db

    def upsert(self, assessment: Assessment) -> None:
        if not isinstance(assessment, Assessment):
            raise TypeError("assessment must be an Assessment")
        item = assessment.item
        payload = json.dumps({"item_id": item.item_id, "title": item.title, "abstract": item.abstract,
            "url": item.url, "source": item.source, "published_at": item.published_at,
            "authors": list(item.authors), "metadata": item.metadata}, ensure_ascii=False, allow_nan=False)
        value = json.dumps({"relevance": assessment.relevance, "matched_topics": list(assessment.matched_topics),
            "summary": assessment.summary, "potential_impact": assessment.potential_impact,
            "risks": list(assessment.risks), "suggested_experiments": list(assessment.suggested_experiments),
            "confidence": assessment.confidence, "created_at": assessment.created_at}, ensure_ascii=False, allow_nan=False)
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT payload FROM research_items WHERE item_id=?", (item.item_id,)).fetchone()
            if existing is not None:
                try:
                    prior_url = json.loads(existing[0])["url"]
                except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
                    raise RuntimeError("stored research item failed integrity validation") from exc
                if prior_url != item.url:
                    raise ValueError("research item ID already belongs to a different URL")
            db.execute("""INSERT INTO research_items(item_id,payload,assessment,status,updated_at)
                VALUES(?,?,?,?,?) ON CONFLICT(item_id) DO UPDATE SET
                payload=excluded.payload, assessment=excluded.assessment,
                status=CASE WHEN research_items.status <> 'candidate' THEN research_items.status ELSE excluded.status END,
                updated_at=excluded.updated_at""", (item.item_id, payload, value, assessment.status, assessment.created_at))
            db.commit()

    def set_status(self, item_id: str, status: str) -> None:
        if not isinstance(item_id, str) or not item_id.strip() or status not in {"reviewed", "accepted", "rejected", "deferred"}:
            raise ValueError("invalid item ID or review status")
        with closing(self._connect()) as db, db:
            cursor = db.execute("UPDATE research_items SET status=? WHERE item_id=?", (status, item_id))
            if cursor.rowcount != 1:
                raise KeyError("research item not found")

    def list_assessments(self, *, limit: int = 100, status: str | None = None) -> list[dict]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1_000:
            raise ValueError("limit must be between 1 and 1000")
        if status is not None and status not in {"candidate", "reviewed", "accepted", "rejected", "deferred"}:
            raise ValueError("invalid status")
        with closing(self._connect()) as db, db:
            if status:
                rows = db.execute("SELECT payload,assessment,status,updated_at FROM research_items WHERE status=? ORDER BY updated_at DESC LIMIT ?", (status, limit)).fetchall()
            else:
                rows = db.execute("SELECT payload,assessment,status,updated_at FROM research_items ORDER BY updated_at DESC LIMIT ?", (limit,)).fetchall()
        return [{"item": json.loads(r[0]), "assessment": json.loads(r[1]), "status": r[2], "updated_at": r[3]} for r in rows]
