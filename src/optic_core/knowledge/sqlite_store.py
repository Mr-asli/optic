"""Transactional SQLite repository for provenance-aware scientific knowledge.

Knowledge records are append/version oriented. Status changes that promote a
claim, hypothesis, relationship, or scientific model pass through explicit
review methods and evidence gates; changing a dataclass field is not sufficient.
"""
from __future__ import annotations

import builtins
from contextlib import closing
from dataclasses import dataclass, replace
import json
import sqlite3
import threading
from pathlib import Path
from typing import Sequence, TypeVar
import hashlib

from ..errors import PersistenceError
from .models import (
    Claim, Document, Evidence, EvidencePolarity, Experiment, ExperimentResult,
    Hypothesis, HypothesisStatus, KnowledgeRecord, RECORD_TYPES, Relationship,
    ResultOutcome, ScientificModel, Source, record_from_dict, record_to_dict,
    utc_now,
)


_KnowledgeRecordT = TypeVar("_KnowledgeRecordT", bound=KnowledgeRecord)


@dataclass(frozen=True, slots=True)
class KnowledgeVersionEntry:
    """Verified record snapshot plus its append-only commit audit metadata."""

    record: KnowledgeRecord
    recorded_at: str
    payload_digest: str
    recorded_by: str
    change_reason: str


class ScientificKnowledgeStore:
    """Versioned SQLite storage with optimistic concurrency and epistemic gates."""

    SCHEMA_VERSION = 3
    MAX_RECORD_BYTES = 1_000_000

    @staticmethod
    def _ensure_current_version_snapshot(
        db: sqlite3.Connection,
        *,
        record_id: str,
        version: int,
        kind: str,
        payload: str,
        payload_digest: str,
        recorded_at: str,
        recorded_by: str,
        change_reason: str,
    ) -> None:
        """Insert a migration baseline or reject a conflicting snapshot."""
        existing = db.execute(
            "SELECT kind,payload,payload_digest "
            "FROM knowledge_record_versions "
            "WHERE record_id=? AND version=?",
            (record_id, version),
        ).fetchone()

        if existing is None:
            db.execute(
                "INSERT INTO knowledge_record_versions "
                "(record_id,version,kind,payload,payload_digest,"
                "recorded_at,recorded_by,change_reason) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (
                    record_id,
                    version,
                    kind,
                    payload,
                    payload_digest,
                    recorded_at,
                    recorded_by,
                    change_reason,
                ),
            )
            return

        existing_kind, existing_payload, existing_digest = existing

        if (
            existing_kind != kind
            or existing_payload != payload
            or existing_digest != payload_digest
        ):
            raise PersistenceError(
                "current knowledge record conflicts with its version snapshot "
                "during migration"
            )

        actual_digest = hashlib.sha256(
            existing_payload.encode("utf-8")
        ).hexdigest()
        if actual_digest != existing_digest:
            raise PersistenceError(
                "current knowledge version snapshot failed digest validation"
            )

    def __init__(self, path: Path, *, timeout: float = 5.0) -> None:
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0 < timeout <= 60:
            raise ValueError("timeout must be greater than zero and at most 60 seconds")
        self.path = Path(path)
        self.timeout = float(timeout)
        self._lock = threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with closing(self._connect()) as db:
                db.execute("PRAGMA journal_mode=WAL")
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE IF NOT EXISTS knowledge_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
                db.execute("""CREATE TABLE IF NOT EXISTS knowledge_records (
                    record_id TEXT PRIMARY KEY,
                    kind TEXT NOT NULL,
                    version INTEGER NOT NULL CHECK(version >= 1),
                    created_at TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    payload_digest TEXT NOT NULL
                )""")
                db.execute("CREATE INDEX IF NOT EXISTS idx_knowledge_kind ON knowledge_records(kind)")
                db.execute("""CREATE TABLE IF NOT EXISTS knowledge_links (
                    source_id TEXT NOT NULL REFERENCES knowledge_records(record_id) ON DELETE RESTRICT,
                    target_id TEXT NOT NULL REFERENCES knowledge_records(record_id) ON DELETE RESTRICT,
                    relation TEXT NOT NULL,
                    PRIMARY KEY(source_id, target_id, relation)
                )""")
                db.execute("""CREATE TABLE IF NOT EXISTS knowledge_record_versions (
                    record_id TEXT NOT NULL REFERENCES knowledge_records(record_id) ON DELETE RESTRICT,
                    version INTEGER NOT NULL CHECK(version >= 1),
                    kind TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    payload_digest TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    recorded_by TEXT NOT NULL DEFAULT 'unspecified',
                    change_reason TEXT NOT NULL DEFAULT '',
                    PRIMARY KEY(record_id, version)
                )""")
                # Databases created by schema 1 or 2 may already have this table
                # without the v3 audit columns. Add only missing columns, inside
                # the same initialization transaction, so the migration is atomic.
                version_columns = {row[1] for row in db.execute("PRAGMA table_info(knowledge_record_versions)")}
                if "recorded_by" not in version_columns:
                    db.execute("ALTER TABLE knowledge_record_versions ADD COLUMN recorded_by TEXT NOT NULL DEFAULT 'unspecified'")
                if "change_reason" not in version_columns:
                    db.execute("ALTER TABLE knowledge_record_versions ADD COLUMN change_reason TEXT NOT NULL DEFAULT ''")
                db.execute("CREATE INDEX IF NOT EXISTS idx_knowledge_versions_recorded ON knowledge_record_versions(recorded_at)")
                row = db.execute("SELECT value FROM knowledge_meta WHERE key='schema_version'").fetchone()
                if row is None:
                    # If metadata is absent in an early/manual deployment, preserve
                    # current records as migration-time baselines. Their historical
                    # commit times and actors are unknown and must not be invented.
                    migration_at = utc_now()
                    legacy_rows = db.execute(
                        "SELECT record_id,kind,version,created_at,payload,payload_digest FROM knowledge_records"
                    ).fetchall()
                    for record_id, kind, version, created_at, payload, digest in legacy_rows:
                        if hashlib.sha256(payload.encode("utf-8")).hexdigest() != digest:
                            raise PersistenceError("knowledge record payload failed digest validation during initialization")
                        self._ensure_current_version_snapshot(
                            db,
                            record_id=record_id,
                            version=version,
                            kind=kind,
                            payload=payload,
                            payload_digest=digest,
                            recorded_at=migration_at,
                            recorded_by="migration:metadata-recovery",
                            change_reason=(
                                "Historical commit metadata unavailable; "
                                "baseline preserved during schema migration."
                            ),
                        )
                    db.execute("INSERT INTO knowledge_meta(key,value) VALUES('schema_version',?)", (str(self.SCHEMA_VERSION),))
                elif row[0] == "1":
                    # Version 1 stored only the latest payload. Preserve that snapshot as
                    # its baseline; older historical payloads cannot be reconstructed.
                    migration_at = utc_now()
                    legacy_rows = db.execute(
                        "SELECT record_id,kind,version,created_at,payload,payload_digest FROM knowledge_records"
                    ).fetchall()
                    for record_id, kind, version, created_at, payload, digest in legacy_rows:
                        if hashlib.sha256(payload.encode("utf-8")).hexdigest() != digest:
                            raise PersistenceError("knowledge record payload failed digest validation during migration")
                        self._ensure_current_version_snapshot(
                            db,
                            record_id=record_id,
                            version=version,
                            kind=kind,
                            payload=payload,
                            payload_digest=digest,
                            recorded_at=migration_at,
                            recorded_by="migration:schema-1-to-3",
                            change_reason=(
                                "Schema 1 retained only the current payload; "
                                "historical commit time and actor were unavailable."
                            ),
                        )
                    db.execute("UPDATE knowledge_meta SET value=? WHERE key='schema_version'", (str(self.SCHEMA_VERSION),))
                elif row[0] == "2":
                    # Schema 2 stored timestamps and payload digests, but not the
                    # actor/reason. Verify every retained current and historical
                    # payload before committing the schema change. A corrupt legacy
                    # snapshot must stop migration without partially upgrading it.
                    for payload, digest in db.execute(
                        "SELECT payload,payload_digest FROM knowledge_records"
                    ).fetchall():
                        if hashlib.sha256(payload.encode("utf-8")).hexdigest() != digest:
                            raise PersistenceError(
                                "current knowledge payload failed digest validation during schema 2 migration"
                            )
                    for payload, digest in db.execute(
                        "SELECT payload,payload_digest FROM knowledge_record_versions"
                    ).fetchall():
                        if hashlib.sha256(payload.encode("utf-8")).hexdigest() != digest:
                            raise PersistenceError(
                                "knowledge version payload failed digest validation during schema 2 migration"
                            )
                    # Every current record must have a retained snapshot
                    # for its exact version. Schema 2 already owns a version
                    # history; silently accepting a missing current snapshot
                    # would create an incomplete history in schema 3.
                    missing_snapshots = db.execute(
                        "SELECT r.record_id,r.version "
                        "FROM knowledge_records AS r "
                        "LEFT JOIN knowledge_record_versions AS v "
                        "ON v.record_id=r.record_id AND v.version=r.version "
                        "WHERE v.record_id IS NULL"
                    ).fetchall()
                    if missing_snapshots:
                        record_id, version = missing_snapshots[0]
                        raise PersistenceError(
                            "current knowledge record is missing its version "
                            f"snapshot during schema 2 migration: {record_id}@{version}"
                        )

                    # The retained current snapshot must agree with the
                    # historical entry for the same record ID and version.
                    matching_snapshots = db.execute(
                        "SELECT r.record_id,r.version,r.kind,r.payload,"
                        "r.payload_digest,v.kind,v.payload,v.payload_digest "
                        "FROM knowledge_records AS r "
                        "JOIN knowledge_record_versions AS v "
                        "ON v.record_id=r.record_id AND v.version=r.version"
                    ).fetchall()

                    for (
                        record_id, version, current_kind, current_payload,
                        current_digest, history_kind, history_payload,
                        history_digest,
                    ) in matching_snapshots:
                        if (
                            current_kind != history_kind
                            or current_payload != history_payload
                            or current_digest != history_digest
                        ):
                            raise PersistenceError(
                                "current knowledge record conflicts with its "
                                "version snapshot during schema 2 migration"
                            )

                    # Preserve timestamps and label missing audit context explicitly
                    # instead of backfilling guessed values.
                    db.execute(
                        "UPDATE knowledge_record_versions SET "
                        "change_reason='Commit actor and reason were not captured by schema 2.' "
                        "WHERE change_reason=''"
                    )
                    db.execute("UPDATE knowledge_meta SET value=? WHERE key='schema_version'", (str(self.SCHEMA_VERSION),))
                elif row[0] != str(self.SCHEMA_VERSION):
                    raise PersistenceError("unsupported knowledge schema; explicit migration is required")
                db.commit()
        except PersistenceError:
            raise
        except (sqlite3.Error, OSError) as exc:
            raise PersistenceError("could not initialize scientific knowledge store") from exc

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=self.timeout, isolation_level="DEFERRED")
        db.execute(f"PRAGMA busy_timeout={int(self.timeout * 1000)}")
        db.execute("PRAGMA foreign_keys=ON")
        return db

    @staticmethod
    def _links(record: KnowledgeRecord) -> tuple[tuple[str, str], ...]:
        if isinstance(record, Document):
            return ((record.source_id, "document_source"),)
        if isinstance(record, Claim):
            return ((record.document_id, "claim_document"),)
        if isinstance(record, Evidence):
            links = [(record.claim_id, "evidence_claim"), (record.source_id, "evidence_source")]
            if record.document_id is not None:
                links.append((record.document_id, "evidence_document"))
            return tuple(links)
        if isinstance(record, Hypothesis):
            return ((record.question_id, "hypothesis_question"),)
        if isinstance(record, Experiment):
            return ((record.hypothesis_id, "experiment_hypothesis"),)
        if isinstance(record, ExperimentResult):
            return ((record.experiment_id, "result_experiment"),)
        if isinstance(record, ScientificModel):
            return tuple((item, "model_evidence") for item in record.evidence_ids)
        if isinstance(record, Relationship):
            links = [(record.subject_id, "relationship_subject"), (record.object_id, "relationship_object")]
            links.extend((item, "relationship_evidence") for item in record.evidence_ids)
            return tuple(links)
        return ()

    @staticmethod
    def _expected_link_kind(relation: str) -> str | None:
        return {
            "document_source": "source",
            "claim_document": "document",
            "evidence_claim": "claim",
            "evidence_source": "source",
            "evidence_document": "document",
            "hypothesis_question": "research_question",
            "experiment_hypothesis": "hypothesis",
            "result_experiment": "experiment",
            "model_evidence": "evidence",
            "relationship_evidence": "evidence",
        }.get(relation)

    @staticmethod
    def _status_value(record: KnowledgeRecord) -> str | None:
        if isinstance(record, Hypothesis):
            return record.status.value
        if isinstance(record, Claim):
            return record.epistemic_status
        if isinstance(record, ScientificModel):
            return record.validation_status
        if isinstance(record, Relationship):
            return record.status
        return None

    @staticmethod
    def _initial_status(record: KnowledgeRecord) -> str | None:
        if isinstance(record, Hypothesis):
            return HypothesisStatus.CANDIDATE.value
        if isinstance(record, Claim):
            return "unverified"
        if isinstance(record, ScientificModel):
            return "unvalidated"
        if isinstance(record, Relationship):
            return "candidate"
        return None

    def put(self, record: KnowledgeRecord, *, expected_version: int | None = None,
            recorded_by: str = "unspecified", change_reason: str = "") -> KnowledgeRecord:
        """Create or update a record without unreviewed promotion.

        ``recorded_by`` and ``change_reason`` are append-only audit context for
        the committed version. Existing callers remain compatible; omitted
        context is explicitly stored as unspecified rather than fabricated.
        """
        return self._put(record, expected_version=expected_version, allow_status_change=False,
                         recorded_by=recorded_by, change_reason=change_reason)

    @staticmethod
    def _validate_commit_context(recorded_by: str, change_reason: str) -> tuple[str, str]:
        if not isinstance(recorded_by, str) or not recorded_by.strip() or len(recorded_by) > 256:
            raise ValueError("recorded_by must be bounded non-empty text")
        if not isinstance(change_reason, str) or len(change_reason) > 10_000:
            raise ValueError("change_reason must be bounded text")
        normalized_reason = change_reason.strip() or "unspecified"
        return recorded_by.strip(), normalized_reason

    @staticmethod
    def _record_from_connection(db: sqlite3.Connection, record_id: str, expected_kind: str):
        row = db.execute(
            "SELECT kind,payload,payload_digest FROM knowledge_records WHERE record_id=?", (record_id,)
        ).fetchone()
        if row is None:
            raise PersistenceError(f"referenced knowledge record does not exist: {record_id}")
        kind, payload, digest = row
        if kind != expected_kind:
            raise PersistenceError(f"referenced record {record_id} must be a {expected_kind} record")
        if hashlib.sha256(payload.encode("utf-8")).hexdigest() != digest:
            raise PersistenceError(f"referenced record payload failed digest validation: {record_id}")
        return record_from_dict(kind, json.loads(payload))

    @staticmethod
    def _record_version(db: sqlite3.Connection, record_id: str, version: int,
                        expected_kind: str) -> KnowledgeRecord:
        row = db.execute(
            "SELECT kind,payload,payload_digest FROM knowledge_record_versions WHERE record_id=? AND version=?",
            (record_id, version),
        ).fetchone()
        if row is None:
            raise PersistenceError(f"referenced record version does not exist: {record_id}@{version}")
        kind, payload, digest = row
        if kind != expected_kind:
            raise PersistenceError(f"referenced record version has the wrong kind: {record_id}@{version}")
        if hashlib.sha256(payload.encode("utf-8")).hexdigest() != digest:
            raise PersistenceError(f"referenced record version failed digest validation: {record_id}@{version}")
        return record_from_dict(kind, json.loads(payload))

    def _pin_evidence_versions(self, db: sqlite3.Connection, evidence: Evidence) -> Evidence:
        claim = self._record_from_connection(db, evidence.claim_id, "claim")
        source = self._record_from_connection(db, evidence.source_id, "source")
        if not isinstance(claim, Claim) or not isinstance(source, Source):
            raise PersistenceError("evidence provenance references are invalid")

        if evidence.claim_version is not None or evidence.source_version is not None:
            if evidence.claim_version is None or evidence.source_version is None:
                raise PersistenceError("evidence claim and source version pins must be supplied together")
            claim_snapshot = self._record_version(db, claim.record_id, evidence.claim_version, "claim")
            source_snapshot = self._record_version(db, source.record_id, evidence.source_version, "source")
            if not isinstance(claim_snapshot, Claim) or not isinstance(source_snapshot, Source):
                raise PersistenceError("evidence provenance pins reference invalid record types")
            claim_version = evidence.claim_version
            source_version = evidence.source_version
        else:
            # Capture the exact versions visible in this write transaction.
            claim_version = claim.version
            source_version = source.version

        document_version = evidence.document_version
        if evidence.document_id is not None:
            if document_version is None:
                document = self._record_from_connection(db, evidence.document_id, "document")
                document_version = document.version
            else:
                document = self._record_version(db, evidence.document_id, document_version, "document")
            if not isinstance(document, Document) or document.source_id != source.record_id:
                raise PersistenceError("evidence document must belong to the referenced evidence source")

        return replace(
            evidence,
            claim_version=claim_version,
            source_version=source_version,
            document_version=document_version,
        )

    def _put(self, record: _KnowledgeRecordT, *, expected_version: int | None,
             allow_status_change: bool, recorded_by: str, change_reason: str) -> _KnowledgeRecordT:
        if not isinstance(record, KnowledgeRecord) or record.KIND not in RECORD_TYPES:
            raise TypeError("record must be a supported KnowledgeRecord")
        if record.version < 1:
            raise PersistenceError("record version must be positive")
        recorded_by, change_reason = self._validate_commit_context(recorded_by, change_reason)
        with self._lock:
            try:
                with closing(self._connect()) as db:
                    db.execute("BEGIN IMMEDIATE")
                    existing = db.execute(
                        "SELECT version,kind,payload,payload_digest FROM knowledge_records WHERE record_id=?",
                        (record.record_id,),
                    ).fetchone()
                    if existing is None:
                        if expected_version not in (None, 0):
                            raise PersistenceError("optimistic concurrency check failed: record does not exist")
                        initial = self._initial_status(record)
                        status = self._status_value(record)
                        if initial is not None and status != initial:
                            raise PersistenceError("epistemic promotion requires an explicit evidence-review operation")
                        version = 1
                    else:
                        current_version, current_kind, current_payload, current_digest = existing
                        if hashlib.sha256(current_payload.encode("utf-8")).hexdigest() != current_digest:
                            raise PersistenceError("existing knowledge record payload failed digest validation")
                        if current_kind != record.KIND:
                            raise PersistenceError("record ID cannot be reused for a different knowledge record kind")
                        if expected_version is None or expected_version != int(current_version):
                            raise PersistenceError("optimistic concurrency check failed: stale or missing expected_version")
                        old_data = json.loads(current_payload)
                        candidate_data = record_to_dict(record)
                        if current_kind in {"evidence", "experiment", "experiment_result"}:
                            prior_content = dict(old_data)
                            candidate_content = dict(candidate_data)
                            prior_content.pop("version", None)
                            candidate_content.pop("version", None)
                            if current_kind == "evidence":
                                # Schema 1/2 Evidence payloads predate the optional
                                # version-pin fields. Normalize missing legacy keys
                                # to their dataclass defaults so an unchanged legacy
                                # record remains readable and idempotent under v3.
                                for field_name in ("claim_version", "source_version", "document_id", "document_version"):
                                    prior_content.setdefault(field_name, None)
                            if prior_content != candidate_content:
                                raise PersistenceError(
                                    f"{current_kind} records are immutable; create a new record ID to preserve provenance"
                                )
                            db.rollback()
                            return replace(record, version=int(current_version))
                        old_status = old_data.get("status", old_data.get("epistemic_status", old_data.get("validation_status")))
                        new_status = self._status_value(record)
                        if old_status != new_status and not allow_status_change:
                            raise PersistenceError("epistemic status changes require an explicit evidence-review operation")
                        version = int(current_version) + 1
                    if existing is None and isinstance(record, Evidence):
                        # Pin source/document/claim revisions inside the same
                        # write transaction. Concurrent updates cannot change the
                        # captured versions between lookup and evidence commit.
                        pinned = self._pin_evidence_versions(db, record)
                        record = replace(
                            record,
                            claim_version=pinned.claim_version,
                            source_version=pinned.source_version,
                            document_version=pinned.document_version,
                        )
                    data = record_to_dict(record)
                    data["version"] = version
                    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
                    encoded = payload.encode("utf-8")
                    if len(encoded) > self.MAX_RECORD_BYTES:
                        raise PersistenceError("knowledge record exceeds the 1 MB storage limit")
                    digest = hashlib.sha256(encoded).hexdigest()
                    links = self._links(record)
                    for target_id, relation in links:
                        if target_id == record.record_id:
                            raise PersistenceError("knowledge record cannot link to itself")
                        if db.execute("SELECT 1 FROM knowledge_records WHERE record_id=?", (target_id,)).fetchone() is None:
                            raise PersistenceError(f"referenced knowledge record does not exist: {target_id}")
                        target_kind = db.execute("SELECT kind FROM knowledge_records WHERE record_id=?", (target_id,)).fetchone()[0]
                        expected_kind = self._expected_link_kind(relation)
                        if expected_kind is not None and target_kind != expected_kind:
                            raise PersistenceError(f"invalid knowledge link: {relation} requires a {expected_kind} record")
                    db.execute("""INSERT INTO knowledge_records(record_id,kind,version,created_at,payload,payload_digest)
                        VALUES(?,?,?,?,?,?) ON CONFLICT(record_id) DO UPDATE SET
                        kind=excluded.kind,version=excluded.version,created_at=excluded.created_at,
                        payload=excluded.payload,payload_digest=excluded.payload_digest""",
                        (record.record_id, record.KIND, version, record.created_at, payload, digest))
                    db.execute("""INSERT INTO knowledge_record_versions
                        (record_id,version,kind,payload,payload_digest,recorded_at,recorded_by,change_reason)
                        VALUES(?,?,?,?,?,?,?,?)""",
                        (record.record_id, version, record.KIND, payload, digest, utc_now(),
                         recorded_by, change_reason))
                    db.execute("DELETE FROM knowledge_links WHERE source_id=?", (record.record_id,))
                    for target_id, relation in links:
                        db.execute("INSERT INTO knowledge_links(source_id,target_id,relation) VALUES(?,?,?)",
                                   (record.record_id, target_id, relation))
                    db.commit()
                return replace(record, version=version) if version != record.version else record
            except PersistenceError:
                raise
            except (sqlite3.Error, TypeError, ValueError, OSError, json.JSONDecodeError) as exc:
                raise PersistenceError("could not save scientific knowledge record") from exc

    def get(self, record_id: str) -> KnowledgeRecord | None:
        if not isinstance(record_id, str) or not record_id.strip():
            raise ValueError("record_id is required")
        try:
            with closing(self._connect()) as db:
                row = db.execute("SELECT kind,payload,payload_digest FROM knowledge_records WHERE record_id=?", (record_id,)).fetchone()
            if row is None:
                return None
            if hashlib.sha256(row[1].encode("utf-8")).hexdigest() != row[2]:
                raise PersistenceError("knowledge record payload failed digest validation")
            return record_from_dict(row[0], json.loads(row[1]))
        except PersistenceError:
            raise
        except (sqlite3.Error, OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError, RecursionError) as exc:
            raise PersistenceError("could not safely read scientific knowledge record") from exc

    def list(self, *, kind: str | None = None, limit: int = 100, offset: int = 0) -> builtins.list[KnowledgeRecord]:
        if kind is not None and (not isinstance(kind, str) or kind not in RECORD_TYPES):
            raise ValueError("unsupported knowledge record kind")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10_000:
            raise ValueError("limit must be between 1 and 10000")
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            raise ValueError("offset must be non-negative")
        try:
            with closing(self._connect()) as db:
                if kind:
                    rows = db.execute("SELECT kind,payload,payload_digest FROM knowledge_records WHERE kind=? ORDER BY created_at,record_id LIMIT ? OFFSET ?", (kind, limit, offset)).fetchall()
                else:
                    rows = db.execute("SELECT kind,payload,payload_digest FROM knowledge_records ORDER BY created_at,record_id LIMIT ? OFFSET ?", (limit, offset)).fetchall()
            records: list[KnowledgeRecord] = []
            for row in rows:
                if hashlib.sha256(row[1].encode("utf-8")).hexdigest() != row[2]:
                    raise PersistenceError("knowledge record payload failed digest validation")
                records.append(record_from_dict(row[0], json.loads(row[1])))
            return records
        except PersistenceError:
            raise
        except (sqlite3.Error, OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError, RecursionError) as exc:
            raise PersistenceError("could not list scientific knowledge records") from exc

    def version_history(self, record_id: str, *, limit: int = 1_000) -> builtins.list[KnowledgeRecord]:
        """Return verified immutable snapshots, oldest first, for a record ID."""
        if not isinstance(record_id, str) or not record_id.strip():
            raise ValueError("record_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10_000:
            raise ValueError("limit must be between 1 and 10000")
        try:
            with closing(self._connect()) as db:
                rows = db.execute(
                    "SELECT kind,payload,payload_digest FROM knowledge_record_versions "
                    "WHERE record_id=? ORDER BY version LIMIT ?", (record_id, limit)
                ).fetchall()
            history: list[KnowledgeRecord] = []
            for kind, payload, digest in rows:
                if hashlib.sha256(payload.encode("utf-8")).hexdigest() != digest:
                    raise PersistenceError("knowledge record version failed digest validation")
                history.append(record_from_dict(kind, json.loads(payload)))
            return history
        except PersistenceError:
            raise
        except (sqlite3.Error, OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError, RecursionError) as exc:
            raise PersistenceError("could not safely read scientific knowledge version history") from exc

    def version_entries(self, record_id: str, *, limit: int = 1_000) -> builtins.list[KnowledgeVersionEntry]:
        """Return verified snapshots with their commit time and audit context.

        Unlike ``version_history()``, this method preserves the commit metadata
        already stored by the repository. New commits that omit a reason record
        ``unspecified`` explicitly; migrated legacy rows retain an explanatory
        migration note rather than fabricated actor or rationale data.
        """
        if not isinstance(record_id, str) or not record_id.strip():
            raise ValueError("record_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10_000:
            raise ValueError("limit must be between 1 and 10000")
        try:
            with closing(self._connect()) as db:
                rows = db.execute(
                    "SELECT kind,payload,payload_digest,recorded_at,recorded_by,change_reason "
                    "FROM knowledge_record_versions WHERE record_id=? ORDER BY version LIMIT ?",
                    (record_id, limit),
                ).fetchall()
            entries: list[KnowledgeVersionEntry] = []
            for kind, payload, digest, recorded_at, recorded_by, change_reason in rows:
                if hashlib.sha256(payload.encode("utf-8")).hexdigest() != digest:
                    raise PersistenceError("knowledge record version failed digest validation")
                entries.append(KnowledgeVersionEntry(
                    record=record_from_dict(kind, json.loads(payload)),
                    recorded_at=recorded_at,
                    payload_digest=digest,
                    recorded_by=recorded_by,
                    change_reason=change_reason,
                ))
            return entries
        except PersistenceError:
            raise
        except (sqlite3.Error, OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError, RecursionError) as exc:
            raise PersistenceError("could not safely read scientific knowledge version entries") from exc

    def _evidence_summary(self, evidence_ids: Sequence[str]) -> tuple[builtins.list[Evidence], set[str], int, int]:
        if len(evidence_ids) > 10_000:
            raise PersistenceError("evidence list exceeds the configured limit")
        evidence: list[Evidence] = []
        for evidence_id in evidence_ids:
            item = self.get(evidence_id)
            if not isinstance(item, Evidence):
                raise PersistenceError(f"referenced evidence record does not exist: {evidence_id}")
            evidence.append(item)
        sources = {item.source_id for item in evidence}
        positive = sum(item.polarity == EvidencePolarity.SUPPORTS for item in evidence)
        negative = sum(item.polarity == EvidencePolarity.CONTRADICTS for item in evidence)
        return evidence, sources, positive, negative

    @staticmethod
    def _review_fields(reviewer: str, rationale: str) -> None:
        if not isinstance(reviewer, str) or not reviewer.strip() or len(reviewer) > 256:
            raise ValueError("reviewer must be bounded non-empty text")
        if not isinstance(rationale, str) or not rationale.strip() or len(rationale) > 10_000:
            raise ValueError("rationale must be bounded non-empty text")

    def _record_status_transition(self, current: _KnowledgeRecordT, updated: _KnowledgeRecordT,
                                  *, expected_version: int, reviewer: str, rationale: str) -> _KnowledgeRecordT:
        history = list(current.metadata.get("status_history", ()))
        history.append({
            "from": self._status_value(current), "to": self._status_value(updated),
            "reviewer": reviewer, "rationale": rationale, "at": utc_now(),
        })
        metadata = dict(current.metadata)
        metadata["status_history"] = history
        updated = replace(updated, metadata=metadata)
        return self._put(updated, expected_version=expected_version, allow_status_change=True,
                         recorded_by=reviewer, change_reason=rationale)

    def transition_hypothesis(self, hypothesis_id: str, status: str, *, expected_version: int,
                              reviewer: str, rationale: str) -> Hypothesis:
        allowed = {"formalized", "tested", "supported", "contested", "validated", "rejected"}
        if status not in allowed:
            raise ValueError("unsupported hypothesis transition")
        self._review_fields(reviewer, rationale)
        current = self.get(hypothesis_id)
        if not isinstance(current, Hypothesis):
            raise PersistenceError("hypothesis does not exist")
        if current.version != expected_version:
            raise PersistenceError("optimistic concurrency check failed for hypothesis")
        if current.status.value == status:
            return current
        if status == "formalized":
            if not current.equations:
                raise PersistenceError("formalization requires at least one explicit mathematical expression")
            from ..science.domains.mathematics import validate_expression
            try:
                for equation in current.equations:
                    validate_expression(equation)
            except ValueError as exc:
                raise PersistenceError("hypothesis contains an invalid mathematical expression") from exc
        if status in {"tested", "supported", "contested", "validated", "rejected"}:
            experiments = [item for item in self.list(kind="experiment", limit=10_000)
                           if isinstance(item, Experiment) and item.hypothesis_id == hypothesis_id]
            experiment_map = {item.record_id: item for item in experiments}
            results = [item for item in self.list(kind="experiment_result", limit=10_000)
                       if isinstance(item, ExperimentResult) and item.experiment_id in experiment_map]
            positive = [item for item in results if item.outcome == ResultOutcome.SUPPORTS]
            negative = [item for item in results if item.outcome == ResultOutcome.CONTRADICTS]
            if status == "tested" and not results:
                raise PersistenceError("tested status requires at least one recorded experiment result")
            if status == "supported" and (not positive or negative):
                raise PersistenceError("supported status requires supporting results and no recorded contradictions")
            if status == "contested" and not (positive and negative):
                raise PersistenceError("contested status requires both supporting and contradicting results")
            if status == "validated":
                independent_experiments = {item.experiment_id for item in positive}
                replicates = {item.replicate_id for item in positive if item.replicate_id}
                if len(independent_experiments) < 2 or len(replicates) < 2 or negative:
                    raise PersistenceError("validated status requires supporting results from at least two experiments with distinct replicate IDs and no recorded contradictions")
            if status == "rejected" and (not negative or positive):
                raise PersistenceError("rejected status requires contradicting results and no recorded supporting results")
        updated = replace(current, status=HypothesisStatus(status))
        result = self._record_status_transition(current, updated, expected_version=expected_version,
                                                reviewer=reviewer, rationale=rationale)
        return result

    def transition_claim(self, claim_id: str, status: str, *, expected_version: int,
                         reviewer: str, rationale: str) -> Claim:
        if status not in {"supported", "contested", "rejected"}:
            raise ValueError("unsupported claim transition")
        self._review_fields(reviewer, rationale)
        current = self.get(claim_id)
        if not isinstance(current, Claim):
            raise PersistenceError("claim does not exist")
        if current.version != expected_version:
            raise PersistenceError("optimistic concurrency check failed for claim")
        if current.epistemic_status == status:
            return current
        evidence = [item for item in self.list(kind="evidence", limit=10_000)
                    if isinstance(item, Evidence) and item.claim_id == claim_id]
        positive = [item for item in evidence if item.polarity == EvidencePolarity.SUPPORTS]
        negative = [item for item in evidence if item.polarity == EvidencePolarity.CONTRADICTS]
        if status == "supported" and (not positive or negative):
            raise PersistenceError("supported claim requires supporting evidence and no recorded contradictions")
        if status == "contested" and not (positive and negative):
            raise PersistenceError("contested claim requires both supporting and contradicting evidence")
        if status == "rejected" and (not negative or positive):
            raise PersistenceError("rejected claim requires contradicting evidence and no supporting evidence")
        updated = replace(current, epistemic_status=status)
        return self._record_status_transition(current, updated, expected_version=expected_version,
                                              reviewer=reviewer, rationale=rationale)

    def transition_scientific_model(self, model_id: str, status: str, *, expected_version: int,
                                    reviewer: str, rationale: str) -> ScientificModel:
        if status not in {"provisional", "validated", "contested", "rejected"}:
            raise ValueError("unsupported scientific model transition")
        self._review_fields(reviewer, rationale)
        current = self.get(model_id)
        if not isinstance(current, ScientificModel):
            raise PersistenceError("scientific model does not exist")
        if current.version != expected_version:
            raise PersistenceError("optimistic concurrency check failed for scientific model")
        if current.validation_status == status:
            return current
        _, sources, positive, negative = self._evidence_summary(current.evidence_ids)
        if status == "provisional" and (positive < 1 or negative):
            raise PersistenceError("provisional model requires at least one supporting evidence record and no contradictions")
        if status == "validated" and (positive < 2 or len(sources) < 2 or negative):
            raise PersistenceError("validated model requires at least two supporting evidence records from independent sources and no contradictions")
        if status == "contested" and not (positive and negative):
            raise PersistenceError("contested model requires supporting and contradicting evidence")
        if status == "rejected" and (negative < 1 or positive):
            raise PersistenceError("rejected model requires contradicting evidence and no supporting evidence")
        updated = replace(current, validation_status=status)
        return self._record_status_transition(current, updated, expected_version=expected_version,
                                              reviewer=reviewer, rationale=rationale)

    def transition_relationship(self, relationship_id: str, status: str, *, expected_version: int,
                                reviewer: str, rationale: str) -> Relationship:
        if status not in {"formalized", "supported", "contested", "validated", "rejected"}:
            raise ValueError("unsupported relationship transition")
        self._review_fields(reviewer, rationale)
        current = self.get(relationship_id)
        if not isinstance(current, Relationship):
            raise PersistenceError("relationship does not exist")
        if current.version != expected_version:
            raise PersistenceError("optimistic concurrency check failed for relationship")
        if current.status == status:
            return current
        _, sources, positive, negative = self._evidence_summary(current.evidence_ids)
        if status == "supported" and (positive < 1 or negative):
            raise PersistenceError("supported relationship requires supporting evidence and no contradictions")
        if status == "contested" and not (positive and negative):
            raise PersistenceError("contested relationship requires supporting and contradicting evidence")
        if status == "validated" and (positive < 2 or len(sources) < 2 or negative):
            raise PersistenceError("validated relationship requires at least two independent supporting sources and no contradictions")
        if status == "rejected" and (negative < 1 or positive):
            raise PersistenceError("rejected relationship requires contradicting evidence and no supporting evidence")
        updated = replace(current, status=status)
        return self._record_status_transition(current, updated, expected_version=expected_version,
                                              reviewer=reviewer, rationale=rationale)

    def integrity_check(self) -> bool:
        try:
            with closing(self._connect()) as db:
                result = db.execute("PRAGMA integrity_check").fetchone()
                violations = db.execute("PRAGMA foreign_key_check").fetchall()
            return bool(result and result[0] == "ok" and not violations)
        except sqlite3.Error as exc:
            raise PersistenceError("could not check scientific knowledge store integrity") from exc
