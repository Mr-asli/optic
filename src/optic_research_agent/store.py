"""Independent SQLite repository for research evidence and human decisions."""
from __future__ import annotations

import json
from contextlib import closing
import sqlite3
from pathlib import Path
from .models import Assessment, json_value, utc_now
from .urls import canonical_url


class ResearchStore:
    SCHEMA_VERSION = 2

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
            db.execute("""CREATE TABLE IF NOT EXISTS research_review_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id TEXT NOT NULL REFERENCES research_items(item_id) ON DELETE RESTRICT,
                from_status TEXT NOT NULL, to_status TEXT NOT NULL,
                reviewer TEXT NOT NULL, rationale TEXT NOT NULL, reviewed_at TEXT NOT NULL)""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_research_review_events_item ON research_review_events(item_id,event_id)")
            row = db.execute("SELECT value FROM research_meta WHERE key='schema_version'").fetchone()
            if row is None:
                db.execute("INSERT INTO research_meta(key,value) VALUES('schema_version',?)", (str(self.SCHEMA_VERSION),))
            elif row[0] == "1":
                # Review events are additive. Existing rows and decisions are preserved;
                # v1 did not store reviewer/rationale history and cannot be backfilled.
                db.execute("UPDATE research_meta SET value=? WHERE key='schema_version'", (str(self.SCHEMA_VERSION),))
            elif row[0] != str(self.SCHEMA_VERSION):
                raise RuntimeError("unsupported research database schema; explicit migration required")

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=self.busy_timeout_ms / 1000)
        db.execute(f"PRAGMA busy_timeout={self.busy_timeout_ms}")
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def upsert(self, assessment: Assessment) -> None:
        if not isinstance(assessment, Assessment):
            raise TypeError("assessment must be an Assessment")
        if assessment.status != "candidate":
            raise ValueError("upsert only accepts candidate assessments; use set_status() for human decisions")
        item = assessment.item
        try:
            incoming_canonical_url = canonical_url(item.url)
        except ValueError as exc:
            raise ValueError("research item URL is invalid") from exc
        payload_data = {"item_id": item.item_id, "title": item.title, "abstract": item.abstract,
            "url": item.url, "source": item.source, "published_at": item.published_at,
            "authors": list(item.authors), "metadata": json_value(item.metadata)}
        payload = json.dumps(payload_data, ensure_ascii=False, allow_nan=False)
        value = json.dumps({"relevance": assessment.relevance, "matched_topics": list(assessment.matched_topics),
            "summary": assessment.summary, "potential_impact": assessment.potential_impact,
            "risks": list(assessment.risks), "suggested_experiments": list(assessment.suggested_experiments),
            "confidence": assessment.confidence, "created_at": assessment.created_at}, ensure_ascii=False, allow_nan=False)
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT payload,status FROM research_items WHERE item_id=?", (item.item_id,)
            ).fetchone()
            if existing is not None:
                try:
                    prior_payload = json.loads(existing[0])
                    if not isinstance(prior_payload, dict) or not isinstance(prior_payload.get("url"), str):
                        raise ValueError("stored payload has no valid URL")
                    prior_url = prior_payload["url"]
                except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
                    raise RuntimeError("stored research item failed integrity validation") from exc
                try:
                    prior_canonical_url = canonical_url(prior_url)
                except ValueError as exc:
                    raise RuntimeError("stored research item failed integrity validation") from exc
                if prior_canonical_url != incoming_canonical_url:
                    raise ValueError("research item ID already belongs to a different URL")

                if existing[1] != "candidate":
                    prior_evidence = dict(prior_payload)
                    incoming_evidence = dict(payload_data)
                    prior_evidence.pop("url")
                    incoming_evidence.pop("url")
                    if prior_evidence != incoming_evidence:
                        raise ValueError(
                            "cannot replace evidence for a human-reviewed research item"
                        )
                    # Human-reviewed records are immutable through upsert.
                    # Preserve payload, assessment, status, timestamp and history.
                    return
            db.execute("""INSERT INTO research_items(item_id,payload,assessment,status,updated_at)
                VALUES(?,?,?,?,?) ON CONFLICT(item_id) DO UPDATE SET
                payload=excluded.payload, assessment=excluded.assessment,
                status=research_items.status, updated_at=excluded.updated_at""",
                (item.item_id, payload, value, "candidate", assessment.created_at))
            db.commit()

    def set_status(self, item_id: str, status: str, *, reviewer: str = "unspecified",
                   rationale: str = "No rationale was supplied by the caller.") -> None:
        """Record a human review decision without erasing its previous status."""
        allowed = {"reviewed", "accepted", "rejected", "deferred"}
        if not isinstance(item_id, str) or not item_id.strip() or len(item_id) > 512:
            raise ValueError("item_id must be bounded non-empty text")
        if not isinstance(status, str) or status not in allowed:
            raise ValueError("invalid review status")
        if not isinstance(reviewer, str) or not reviewer.strip() or len(reviewer) > 256:
            raise ValueError("reviewer must be bounded non-empty text")
        if not isinstance(rationale, str) or len(rationale) > 10_000:
            raise ValueError("rationale must be bounded text")
        reviewed_at = utc_now()
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT status FROM research_items WHERE item_id=?", (item_id,)).fetchone()
            if row is None:
                db.rollback()
                raise KeyError("research item not found")
            previous_status = row[0]
            if previous_status != status:
                db.execute(
                    "INSERT INTO research_review_events(item_id,from_status,to_status,reviewer,rationale,reviewed_at) "
                    "VALUES(?,?,?,?,?,?)",
                    (item_id, previous_status, status, reviewer.strip(), rationale, reviewed_at),
                )
                db.execute("UPDATE research_items SET status=?,updated_at=? WHERE item_id=?",
                           (status, reviewed_at, item_id))
            db.commit()

    def list_review_history(self, item_id: str, *, limit: int = 100) -> list[dict[str, str]]:
        if not isinstance(item_id, str) or not item_id.strip() or len(item_id) > 512:
            raise ValueError("item_id must be bounded non-empty text")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1_000:
            raise ValueError("limit must be between 1 and 1000")
        with closing(self._connect()) as db:
            rows = db.execute(
                "SELECT from_status,to_status,reviewer,rationale,reviewed_at "
                "FROM research_review_events WHERE item_id=? ORDER BY event_id DESC LIMIT ?",
                (item_id, limit),
            ).fetchall()
        return [{"from_status": row[0], "to_status": row[1], "reviewer": row[2],
                 "rationale": row[3], "reviewed_at": row[4]} for row in rows]

    def list_assessments(self, *, limit: int = 100, status: str | None = None) -> list[dict]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1_000:
            raise ValueError("limit must be between 1 and 1000")
        if status is not None and (not isinstance(status, str) or status not in {"candidate", "reviewed", "accepted", "rejected", "deferred"}):
            raise ValueError("invalid status")
        with closing(self._connect()) as db, db:
            if status:
                rows = db.execute("SELECT payload,assessment,status,updated_at FROM research_items WHERE status=? ORDER BY updated_at DESC LIMIT ?", (status, limit)).fetchall()
            else:
                rows = db.execute("SELECT payload,assessment,status,updated_at FROM research_items ORDER BY updated_at DESC LIMIT ?", (limit,)).fetchall()
        return [{"item": json.loads(r[0]), "assessment": json.loads(r[1]), "status": r[2], "updated_at": r[3]} for r in rows]
