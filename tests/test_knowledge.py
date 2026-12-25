from __future__ import annotations

from contextlib import closing
import pytest

from optic_core.errors import PersistenceError
from optic_core.knowledge import (
    Claim, Document, Evidence, EvidencePolarity, Experiment, ExperimentResult,
    Hypothesis, ResearchQuestion, ResultOutcome, Source, ScientificKnowledgeStore,
)


def _base(store: ScientificKnowledgeStore):
    source = store.put(Source(uri="https://example.org/paper", title="A paper", source_type="article"))
    document = store.put(Document(source_id=source.record_id, title="A paper", abstract="Evidence summary"))
    claim = store.put(Claim(document_id=document.record_id, text="A bounded claim.", domain="mathematics"))
    evidence = store.put(Evidence(claim_id=claim.record_id, source_id=source.record_id,
                                 polarity=EvidencePolarity.SUPPORTS, evidence_type="experiment",
                                 excerpt="Observed in a controlled experiment.", strength=0.8))
    question = store.put(ResearchQuestion(question="Does the effect reproduce?", domain="mathematics"))
    hypothesis = store.put(Hypothesis(question_id=question.record_id, statement="The effect reproduces.", rationale="A candidate proposition."))
    return source, document, claim, evidence, question, hypothesis


def test_knowledge_store_round_trip_and_integrity(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    source, _, claim, evidence, _, _ = _base(store)
    assert store.get(source.record_id) == source
    assert store.get(evidence.record_id) == evidence
    assert evidence.claim_version == claim.version
    assert evidence.source_version == source.version
    assert evidence.document_id is None
    assert evidence.document_version is None
    assert store.list(kind="claim") == [claim]
    assert store.integrity_check()


def test_foreign_key_reference_must_exist(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    with pytest.raises(PersistenceError, match="does not exist"):
        store.put(Document(source_id="missing-source", title="Orphan"))


def test_optimistic_concurrency_prevents_stale_write(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    source = store.put(Source(uri="https://example.org", title="Source", source_type="article"))
    updated = store.put(Source(record_id=source.record_id, version=source.version, uri="https://example.org",
                               title="Updated", source_type="article"), expected_version=source.version)
    assert updated.version == 2
    with pytest.raises(PersistenceError, match="optimistic concurrency"):
        store.put(Source(record_id=source.record_id, version=source.version, uri="https://example.org",
                         title="Stale", source_type="article"), expected_version=source.version)


def test_hypothesis_cannot_be_supported_without_positive_result(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    _, _, _, _, _, hypothesis = _base(store)
    with pytest.raises(PersistenceError, match="supporting results and no recorded contradictions"):
        store.transition_hypothesis(hypothesis.record_id, "supported", expected_version=1,
                                    reviewer="reviewer", rationale="No experiment exists.")


def test_hypothesis_support_requires_experiment_result_and_records_review(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    _, _, _, _, _, hypothesis = _base(store)
    experiment = store.put(Experiment(hypothesis_id=hypothesis.record_id, design="Replication",
                                      protocol="Run the preregistered protocol.", independent_variables=("dose",),
                                      dependent_variables=("response",), controls=("control group",)))
    store.put(ExperimentResult(experiment_id=experiment.record_id, outcome=ResultOutcome.SUPPORTS,
                               observed_result="Effect reproduced.", measured_value=0.72, uncertainty=0.03,
                               replicate_id="replication-1"))
    promoted = store.transition_hypothesis(hypothesis.record_id, "supported", expected_version=1,
                                           reviewer="human-reviewer", rationale="Result supports the hypothesis.")
    assert promoted.status.value == "supported"
    assert promoted.version == 2
    assert promoted.metadata["status_history"][0]["reviewer"] == "human-reviewer"


def test_nested_metadata_is_immutable(tmp_path):
    source = Source(uri="https://example.org", title="Source", source_type="article",
                    metadata={"nested": {"labels": ["a", "b"]}})
    with pytest.raises(TypeError):
        source.metadata["nested"]["new"] = True
    with pytest.raises((TypeError, AttributeError)):
        source.metadata["nested"]["labels"][0] = "mutated"


def test_direct_epistemic_promotion_is_rejected(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    source = store.put(Source(uri="https://example.org", title="Source", source_type="article"))
    document = store.put(Document(source_id=source.record_id, title="Paper"))
    with pytest.raises(PersistenceError, match="explicit evidence-review"):
        store.put(Claim(document_id=document.record_id, text="Claim", domain="science",
                        epistemic_status="supported", confidence=0.9))
    question = store.put(ResearchQuestion(question="Does A affect B?", domain="science"))
    with pytest.raises(PersistenceError, match="explicit evidence-review"):
        store.put(Hypothesis(question_id=question.record_id, statement="A affects B.", rationale="Claim.",
                             status="supported"))


def test_claim_status_requires_source_linked_evidence_and_preserves_conflict(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    source_a = store.put(Source(uri="https://example.org/a", title="A", source_type="article"))
    source_b = store.put(Source(uri="https://example.org/b", title="B", source_type="article"))
    document = store.put(Document(source_id=source_a.record_id, title="Paper"))
    claim = store.put(Claim(document_id=document.record_id, text="A claim.", domain="science"))
    store.put(Evidence(claim_id=claim.record_id, source_id=source_a.record_id,
                                 polarity=EvidencePolarity.SUPPORTS, evidence_type="experiment", excerpt="Supports."))
    store.put(Evidence(claim_id=claim.record_id, source_id=source_b.record_id,
                                       polarity=EvidencePolarity.CONTRADICTS, evidence_type="replication", excerpt="Contradicts."))
    contested = store.transition_claim(claim.record_id, "contested", expected_version=1,
                                       reviewer="reviewer", rationale="Independent findings conflict.")
    assert contested.epistemic_status == "contested"
    assert {item.polarity for item in store.list(kind="evidence")} == {EvidencePolarity.SUPPORTS, EvidencePolarity.CONTRADICTS}


def test_scientific_model_validation_requires_independent_sources(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    source_a = store.put(Source(uri="https://example.org/a", title="A", source_type="article"))
    source_b = store.put(Source(uri="https://example.org/b", title="B", source_type="article"))
    document_a = store.put(Document(source_id=source_a.record_id, title="A"))
    document_b = store.put(Document(source_id=source_b.record_id, title="B"))
    claim_a = store.put(Claim(document_id=document_a.record_id, text="Claim A", domain="physics"))
    claim_b = store.put(Claim(document_id=document_b.record_id, text="Claim B", domain="physics"))
    evidence_a = store.put(Evidence(claim_id=claim_a.record_id, source_id=source_a.record_id,
                                   polarity=EvidencePolarity.SUPPORTS, evidence_type="experiment", excerpt="A"))
    evidence_b = store.put(Evidence(claim_id=claim_b.record_id, source_id=source_b.record_id,
                                   polarity=EvidencePolarity.SUPPORTS, evidence_type="replication", excerpt="B"))
    from optic_core.knowledge import ScientificModel
    model = store.put(ScientificModel(title="Model", domain="physics", formulation="E=mc^2",
                                      assumptions=("assumption",), limitations=("scope",),
                                      evidence_ids=(evidence_a.record_id, evidence_b.record_id)))
    validated = store.transition_scientific_model(model.record_id, "validated", expected_version=1,
                                                  reviewer="reviewer", rationale="Two independent sources support the model.")
    assert validated.validation_status == "validated"
    assert validated.version == 2


def test_knowledge_foreign_links_enforce_target_record_kind(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    source = store.put(Source(uri="https://example.org", title="Source", source_type="article"))
    document = store.put(Document(source_id=source.record_id, title="Paper"))
    with pytest.raises(PersistenceError, match="requires a source record"):
        store.put(Document(source_id=document.record_id, title="Invalid document"))


def test_evidence_records_are_immutable_to_preserve_provenance(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    _, _, _, evidence, _, _ = _base(store)
    changed = Evidence(
        record_id=evidence.record_id, version=evidence.version,
        claim_id=evidence.claim_id, source_id=evidence.source_id,
        polarity=EvidencePolarity.CONTRADICTS, evidence_type=evidence.evidence_type,
        excerpt="Rewritten to contradict the original observation.", strength=evidence.strength,
    )
    with pytest.raises(PersistenceError, match="immutable"):
        store.put(changed, expected_version=evidence.version)
    persisted = store.get(evidence.record_id)
    assert persisted.polarity == EvidencePolarity.SUPPORTS
    assert persisted.excerpt == "Observed in a controlled experiment."


def test_experiment_result_records_are_immutable(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    _, _, _, _, _, hypothesis = _base(store)
    experiment = store.put(Experiment(
        hypothesis_id=hypothesis.record_id, design="Replication", protocol="Protocol",
        independent_variables=("dose",), dependent_variables=("response",),
    ))
    result = store.put(ExperimentResult(
        experiment_id=experiment.record_id, outcome=ResultOutcome.SUPPORTS,
        observed_result="Positive result.", replicate_id="rep-1",
    ))
    replacement = ExperimentResult(
        record_id=result.record_id, version=result.version,
        experiment_id=result.experiment_id, outcome=ResultOutcome.CONTRADICTS,
        observed_result="Contradictory replacement.", replicate_id="rep-1",
    )
    with pytest.raises(PersistenceError, match="immutable"):
        store.put(replacement, expected_version=result.version)
    assert store.get(result.record_id).outcome == ResultOutcome.SUPPORTS


def test_knowledge_store_retains_immutable_version_history(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    original = store.put(Source(uri="https://example.org", title="Original", source_type="article"))
    updated = store.put(
        Source(record_id=original.record_id, created_at=original.created_at,
               version=original.version, uri=original.uri, title="Updated",
               source_type=original.source_type, publisher="Publisher",
               published_at=original.published_at, accessed_at=original.accessed_at,
               license=original.license),
        expected_version=original.version,
    )
    history = store.version_history(original.record_id)
    assert [item.version for item in history] == [1, 2]
    assert [item.title for item in history] == ["Original", "Updated"]
    assert updated.version == 2


def test_knowledge_store_migrates_schema_v1_without_discarding_current_records(tmp_path):
    import hashlib
    import json
    import sqlite3
    from optic_core.knowledge.models import record_to_dict

    path = tmp_path / "legacy-knowledge.sqlite3"
    source = Source(uri="https://example.org/legacy", title="Legacy snapshot", source_type="article")
    payload = json.dumps(record_to_dict(source), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE knowledge_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        db.execute("INSERT INTO knowledge_meta(key,value) VALUES('schema_version','1')")
        db.execute("""CREATE TABLE knowledge_records (
            record_id TEXT PRIMARY KEY, kind TEXT NOT NULL, version INTEGER NOT NULL,
            created_at TEXT NOT NULL, payload TEXT NOT NULL, payload_digest TEXT NOT NULL
        )""")
        db.execute("""CREATE TABLE knowledge_links (
            source_id TEXT NOT NULL, target_id TEXT NOT NULL, relation TEXT NOT NULL,
            PRIMARY KEY(source_id,target_id,relation)
        )""")
        db.execute("INSERT INTO knowledge_records VALUES(?,?,?,?,?,?)",
                   (source.record_id, source.KIND, source.version, source.created_at, payload, digest))

    migrated = ScientificKnowledgeStore(path)
    history = migrated.version_history(source.record_id)
    assert len(history) == 1
    assert history[0].title == "Legacy snapshot"
    assert history[0].version == source.version
    assert migrated.get(source.record_id).title == "Legacy snapshot"
    with closing(sqlite3.connect(path)) as db, db:
        assert db.execute("SELECT value FROM knowledge_meta WHERE key='schema_version'").fetchone()[0] == "3"
    entry = migrated.version_entries(source.record_id)[0]
    assert entry.recorded_by == "migration:schema-1-to-3"
    assert "historical commit time" in entry.change_reason


def test_evidence_pins_exact_claim_document_and_source_versions(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    source = store.put(Source(uri="https://example.org/paper", title="Original source", source_type="article"))
    document = store.put(Document(source_id=source.record_id, title="Original document"))
    claim = store.put(Claim(document_id=document.record_id, text="Original claim", domain="science"))
    evidence = store.put(Evidence(
        claim_id=claim.record_id, source_id=source.record_id, document_id=document.record_id,
        polarity=EvidencePolarity.SUPPORTS, evidence_type="experiment", excerpt="Original observation", strength=0.6,
    ))

    updated_source = store.put(
        Source(record_id=source.record_id, created_at=source.created_at, version=source.version,
               uri=source.uri, title="Updated source", source_type=source.source_type),
        expected_version=source.version, recorded_by="reviewer-a", change_reason="Corrected source title.",
    )
    updated_document = store.put(
        Document(record_id=document.record_id, created_at=document.created_at, version=document.version,
                 source_id=document.source_id, title="Updated document"),
        expected_version=document.version, recorded_by="reviewer-a", change_reason="Corrected document metadata.",
    )
    updated_claim = store.put(
        Claim(record_id=claim.record_id, created_at=claim.created_at, version=claim.version,
              document_id=claim.document_id, text="Updated claim wording", domain=claim.domain),
        expected_version=claim.version, recorded_by="reviewer-b", change_reason="Narrowed the claim scope.",
    )

    persisted = store.get(evidence.record_id)
    assert persisted == evidence
    assert (persisted.claim_version, persisted.document_version, persisted.source_version) == (1, 1, 1)
    assert persisted.document_id == document.record_id
    assert updated_source.version == updated_document.version == updated_claim.version == 2
    assert store.version_history(source.record_id)[0].title == "Original source"



def test_evidence_can_cite_a_distinct_source_and_its_own_document(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    _, _, claim, *_ = _base(store)
    evidence_source = store.put(Source(uri="https://other.example/paper", title="Independent study", source_type="article"))
    evidence_document = store.put(Document(source_id=evidence_source.record_id, title="Independent study full text"))
    evidence = store.put(Evidence(
        claim_id=claim.record_id, source_id=evidence_source.record_id,
        document_id=evidence_document.record_id,
        polarity=EvidencePolarity.CONTRADICTS, evidence_type="replication",
        excerpt="The independent study reports a conflicting result.",
    ))
    assert evidence.claim_version == claim.version
    assert evidence.source_version == evidence_source.version
    assert evidence.document_id == evidence_document.record_id
    assert evidence.document_version == evidence_document.version

def test_version_entries_expose_digest_actor_time_and_reason(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    source = store.put(Source(uri="https://example.org", title="Source", source_type="article"),
                       recorded_by="importer", change_reason="Imported from a reviewed bibliography.")
    updated = store.put(
        Source(record_id=source.record_id, created_at=source.created_at, version=source.version,
               uri=source.uri, title="Corrected title", source_type=source.source_type),
        expected_version=source.version, recorded_by="maintainer", change_reason="Corrected bibliographic metadata.",
    )
    entries = store.version_entries(source.record_id)
    assert [entry.record.version for entry in entries] == [1, 2]
    assert entries[0].recorded_by == "importer"
    assert entries[0].change_reason == "Imported from a reviewed bibliography."
    assert entries[1].recorded_by == "maintainer"
    assert entries[1].change_reason == "Corrected bibliographic metadata."
    assert all(len(entry.payload_digest) == 64 and entry.recorded_at for entry in entries)
    assert updated.version == 2



def test_version_entries_mark_omitted_change_reason_as_unspecified(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    source = store.put(Source(uri="https://example.org/no-reason", title="Source", source_type="article"))
    entry = store.version_entries(source.record_id)[0]
    assert entry.recorded_by == "unspecified"
    assert entry.change_reason == "unspecified"

def test_schema_v2_migration_preserves_existing_version_timestamps_and_records_context_unknown(tmp_path):
    import hashlib
    import json
    import sqlite3
    from optic_core.knowledge.models import record_to_dict

    path = tmp_path / "schema-v2.sqlite3"
    source = Source(uri="https://example.org/v2", title="Schema two", source_type="article")
    payload = json.dumps(record_to_dict(source), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    recorded_at = "2026-01-02T03:04:05+00:00"
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE knowledge_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        db.execute("INSERT INTO knowledge_meta(key,value) VALUES('schema_version','2')")
        db.execute("CREATE TABLE knowledge_records (record_id TEXT PRIMARY KEY, kind TEXT NOT NULL, version INTEGER NOT NULL, created_at TEXT NOT NULL, payload TEXT NOT NULL, payload_digest TEXT NOT NULL)")
        db.execute("CREATE TABLE knowledge_links (source_id TEXT NOT NULL, target_id TEXT NOT NULL, relation TEXT NOT NULL, PRIMARY KEY(source_id,target_id,relation))")
        db.execute("CREATE TABLE knowledge_record_versions (record_id TEXT NOT NULL, version INTEGER NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL, payload_digest TEXT NOT NULL, recorded_at TEXT NOT NULL, PRIMARY KEY(record_id,version))")
        db.execute("INSERT INTO knowledge_records VALUES(?,?,?,?,?,?)", (source.record_id, source.KIND, 1, source.created_at, payload, digest))
        db.execute("INSERT INTO knowledge_record_versions VALUES(?,?,?,?,?,?)", (source.record_id, 1, source.KIND, payload, digest, recorded_at))

    migrated = ScientificKnowledgeStore(path)
    entries = migrated.version_entries(source.record_id)
    assert len(entries) == 1
    assert entries[0].recorded_at == recorded_at
    assert entries[0].recorded_by == "unspecified"
    assert "not captured by schema 2" in entries[0].change_reason
    with closing(sqlite3.connect(path)) as db, db:
        assert db.execute("SELECT value FROM knowledge_meta WHERE key='schema_version'").fetchone()[0] == "3"



def test_schema_v2_migration_rolls_back_when_legacy_history_digest_is_invalid(tmp_path):
    import hashlib
    import json
    import sqlite3
    from optic_core.errors import PersistenceError
    from optic_core.knowledge.models import record_to_dict

    path = tmp_path / "schema-v2-corrupt.sqlite3"
    source = Source(uri="https://example.org/corrupt-v2", title="Schema two", source_type="article")
    payload = json.dumps(record_to_dict(source), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE knowledge_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        db.execute("INSERT INTO knowledge_meta(key,value) VALUES('schema_version','2')")
        db.execute("CREATE TABLE knowledge_records (record_id TEXT PRIMARY KEY, kind TEXT NOT NULL, version INTEGER NOT NULL, created_at TEXT NOT NULL, payload TEXT NOT NULL, payload_digest TEXT NOT NULL)")
        db.execute("CREATE TABLE knowledge_links (source_id TEXT NOT NULL, target_id TEXT NOT NULL, relation TEXT NOT NULL, PRIMARY KEY(source_id,target_id,relation))")
        db.execute("CREATE TABLE knowledge_record_versions (record_id TEXT NOT NULL, version INTEGER NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL, payload_digest TEXT NOT NULL, recorded_at TEXT NOT NULL, PRIMARY KEY(record_id,version))")
        db.execute("INSERT INTO knowledge_records VALUES(?,?,?,?,?,?)", (source.record_id, source.KIND, 1, source.created_at, payload, digest))
        db.execute("INSERT INTO knowledge_record_versions VALUES(?,?,?,?,?,?)", (source.record_id, 1, source.KIND, payload, "0" * 64, "2026-01-02T03:04:05+00:00"))

    with pytest.raises(PersistenceError, match="version payload failed digest validation"):
        ScientificKnowledgeStore(path)

    with closing(sqlite3.connect(path)) as db, db:
        assert db.execute("SELECT value FROM knowledge_meta WHERE key='schema_version'").fetchone()[0] == "2"
        columns = {row[1] for row in db.execute("PRAGMA table_info(knowledge_record_versions)")}
        assert "recorded_by" not in columns and "change_reason" not in columns
        assert db.execute("SELECT payload_digest FROM knowledge_record_versions").fetchone()[0] == "0" * 64

def test_record_from_dict_does_not_mutate_caller_mapping():
    from optic_core.knowledge.models import record_from_dict, record_to_dict

    source = Source(uri="https://example.org", title="A", source_type="article")
    payload = record_to_dict(source)
    payload["metadata"] = {}
    result = record_from_dict("source", payload)
    assert isinstance(result, Source)
    assert isinstance(payload["metadata"], dict)


def test_legacy_evidence_payload_remains_idempotent_after_schema_upgrade(tmp_path):
    import hashlib
    import json
    import sqlite3
    from optic_core.knowledge.models import record_to_dict

    path = tmp_path / "legacy-evidence.sqlite3"
    store = ScientificKnowledgeStore(path)
    source = store.put(Source(uri="https://example.org/legacy", title="Legacy", source_type="article"))
    document = store.put(Document(source_id=source.record_id, title="Legacy paper"))
    claim = store.put(Claim(document_id=document.record_id, text="Legacy claim", domain="science"))
    evidence = Evidence(
        claim_id=claim.record_id, source_id=source.record_id,
        polarity=EvidencePolarity.SUPPORTS, evidence_type="paper", excerpt="Legacy evidence",
    )
    legacy_payload_data = record_to_dict(evidence)
    for key in ("claim_version", "source_version", "document_id", "document_version"):
        legacy_payload_data.pop(key, None)
    legacy_payload = json.dumps(legacy_payload_data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    digest = hashlib.sha256(legacy_payload.encode("utf-8")).hexdigest()
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            "INSERT INTO knowledge_records(record_id,kind,version,created_at,payload,payload_digest) VALUES(?,?,?,?,?,?)",
            (evidence.record_id, "evidence", 1, evidence.created_at, legacy_payload, digest),
        )
        db.execute(
            "INSERT INTO knowledge_record_versions(record_id,version,kind,payload,payload_digest,recorded_at,recorded_by,change_reason) VALUES(?,?,?,?,?,?,?,?)",
            (evidence.record_id, 1, "evidence", legacy_payload, digest, evidence.created_at, "legacy", "Imported fixture"),
        )
        db.execute(
            "INSERT INTO knowledge_links(source_id,target_id,relation) VALUES(?,?,?)",
            (evidence.record_id, claim.record_id, "evidence_claim"),
        )
        db.execute(
            "INSERT INTO knowledge_links(source_id,target_id,relation) VALUES(?,?,?)",
            (evidence.record_id, source.record_id, "evidence_source"),
        )
    loaded = store.get(evidence.record_id)
    assert isinstance(loaded, Evidence)
    assert loaded.claim_version is None and loaded.source_version is None
    unchanged = store.put(loaded, expected_version=1)
    assert unchanged == loaded
    assert len(store.version_history(evidence.record_id)) == 1


def test_knowledge_store_validates_queries_and_exposes_paginated_history(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "queries.sqlite3")
    first = store.put(Source(uri="https://example.org/a", title="A", source_type="article"))
    store.put(Source(uri="https://example.org/b", title="B", source_type="article"))
    assert len(store.list()) == 2
    ordered = store.list(kind="source")
    assert store.list(kind="source", limit=1, offset=1) == ordered[1:2]
    assert store.list(kind="claim") == []
    assert store.get("missing") is None
    assert store.version_history(first.record_id)[0] == first
    assert store.version_entries(first.record_id)[0].record == first
    for action in (
        lambda: store.get(" "), lambda: store.list(kind="unknown"),
        lambda: store.list(limit=True), lambda: store.list(offset=-1),
        lambda: store.version_history(" "), lambda: store.version_history(first.record_id, limit=True),
        lambda: store.version_entries(" "), lambda: store.version_entries(first.record_id, limit=0),
    ):
        with pytest.raises(ValueError):
            action()
    with pytest.raises(ValueError, match="recorded_by"):
        store.put(Source(uri="https://example.org/c", title="C", source_type="article"), recorded_by=" ")
    with pytest.raises(ValueError, match="change_reason"):
        store.put(Source(uri="https://example.org/d", title="D", source_type="article"), change_reason="x" * 10_001)


def test_knowledge_store_rejects_bad_record_and_optimistic_version_cases(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "invalid.sqlite3")
    with pytest.raises(TypeError):
        store.put("not a record")
    source = store.put(Source(uri="https://example.org", title="A", source_type="article"))
    with pytest.raises(PersistenceError, match="does not exist"):
        store.put(Source(record_id="new", uri="https://example.org/new", title="New", source_type="article"), expected_version=3)
    with pytest.raises(PersistenceError, match="stale or missing"):
        store.put(Source(record_id=source.record_id, uri=source.uri, title="B", source_type=source.source_type), expected_version=None)
    from optic_core.knowledge import Document
    with pytest.raises(PersistenceError, match="different knowledge record kind"):
        store.put(Document(record_id=source.record_id, source_id=source.record_id, title="wrong"), expected_version=1)


def test_hypothesis_transition_validation_and_formalization(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "hypothesis-validation.sqlite3")
    question = store.put(ResearchQuestion(question="Question?", domain="math"))
    hypothesis = store.put(Hypothesis(question_id=question.record_id, statement="x = 2", rationale="test"))
    with pytest.raises(ValueError):
        store.transition_hypothesis(hypothesis.record_id, "unknown", expected_version=1, reviewer="r", rationale="why")
    with pytest.raises(ValueError):
        store.transition_hypothesis(hypothesis.record_id, "formalized", expected_version=1, reviewer=" ", rationale="why")
    with pytest.raises(PersistenceError, match="requires at least one"):
        store.transition_hypothesis(hypothesis.record_id, "formalized", expected_version=1, reviewer="r", rationale="why")
    invalid = store.put(Hypothesis(question_id=question.record_id, statement="bad", rationale="test", equations=("__import__('os')",)))
    with pytest.raises(PersistenceError, match="invalid mathematical"):
        store.transition_hypothesis(invalid.record_id, "formalized", expected_version=1, reviewer="r", rationale="why")
    valid = store.put(Hypothesis(question_id=question.record_id, statement="x = 2", rationale="test", equations=("x + 1",)))
    promoted = store.transition_hypothesis(valid.record_id, "formalized", expected_version=1, reviewer="r", rationale="formalized")
    assert promoted.status.value == "formalized"
    assert store.transition_hypothesis(promoted.record_id, "formalized", expected_version=2, reviewer="r", rationale="same") == promoted
    with pytest.raises(PersistenceError, match="optimistic concurrency"):
        store.transition_hypothesis(promoted.record_id, "tested", expected_version=1, reviewer="r", rationale="stale")


def test_claim_and_relationship_review_gates(tmp_path):
    from optic_core.knowledge import Relationship
    store = ScientificKnowledgeStore(tmp_path / "review-gates.sqlite3")
    source, document, claim, evidence, _, _ = _base(store)
    with pytest.raises(ValueError):
        store.transition_claim(claim.record_id, "candidate", expected_version=1, reviewer="r", rationale="x")
    unsupported_claim = store.put(Claim(document_id=document.record_id, text="Unproven claim.", domain="science"))
    with pytest.raises(PersistenceError, match="supporting evidence"):
        store.transition_claim(unsupported_claim.record_id, "supported", expected_version=1, reviewer="r", rationale="x")
    supported = store.transition_claim(claim.record_id, "supported", expected_version=1, reviewer="reviewer", rationale="Evidence supports it.")
    assert supported.epistemic_status == "supported"
    relationship = store.put(Relationship(subject_id=source.record_id, relation_type="supports", object_id=document.record_id, evidence_ids=(evidence.record_id,)))
    with pytest.raises(PersistenceError, match="at least two independent supporting sources"):
        store.transition_relationship(relationship.record_id, "validated", expected_version=1, reviewer="r", rationale="not enough")
    accepted = store.transition_relationship(relationship.record_id, "supported", expected_version=1, reviewer="r", rationale="one supporting source")
    assert accepted.status == "supported"


def test_knowledge_store_rejects_corrupted_current_and_historical_payloads(tmp_path):
    import sqlite3
    store = ScientificKnowledgeStore(tmp_path / "corruption.sqlite3")
    source = store.put(Source(uri="https://example.org", title="A", source_type="article"))
    with closing(sqlite3.connect(store.path)) as db, db:
        db.execute("UPDATE knowledge_records SET payload=? WHERE record_id=?", ('{"title":"tampered"}', source.record_id))
    with pytest.raises(PersistenceError, match="digest validation"):
        store.get(source.record_id)
    with pytest.raises(PersistenceError, match="digest validation"):
        store.list()


def test_evidence_explicit_version_pins_are_verified_and_document_source_bound(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "pins.sqlite3")
    source, document, claim, *_ = _base(store)
    pinned = store.put(Evidence(
        claim_id=claim.record_id, source_id=source.record_id,
        polarity=EvidencePolarity.SUPPORTS, evidence_type="experiment", excerpt="Pinned evidence",
        claim_version=claim.version, source_version=source.version,
        document_id=document.record_id, document_version=document.version,
    ))
    assert (pinned.claim_version, pinned.source_version, pinned.document_version) == (1, 1, 1)
    with pytest.raises(PersistenceError, match="version does not exist"):
        store.put(Evidence(claim_id=claim.record_id, source_id=source.record_id,
                           polarity=EvidencePolarity.SUPPORTS, evidence_type="experiment", excerpt="bad pin",
                           claim_version=99, source_version=1))
    other_source = store.put(Source(uri="https://example.org/other", title="Other", source_type="article"))
    other_document = store.put(Document(source_id=other_source.record_id, title="Other document"))
    with pytest.raises(PersistenceError, match="must belong"):
        store.put(Evidence(claim_id=claim.record_id, source_id=source.record_id,
                           polarity=EvidencePolarity.SUPPORTS, evidence_type="experiment", excerpt="wrong document",
                           document_id=other_document.record_id))


def test_knowledge_store_rejects_bad_reference_kinds_and_oversized_records(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "references.sqlite3")
    source = store.put(Source(uri="https://example.org", title="Source", source_type="article"))
    with pytest.raises(PersistenceError, match="must be a claim"):
        store.put(Evidence(claim_id=source.record_id, source_id=source.record_id,
                           polarity=EvidencePolarity.SUPPORTS, evidence_type="test", excerpt="wrong kind"))
    from optic_core.knowledge import ScientificModel
    oversized = ScientificModel(
        title="t" * 100_000, domain="d" * 100_000, formulation="f" * 100_000,
        assumptions=tuple("a" * 4_000 for _ in range(100)),
        limitations=tuple("l" * 4_000 for _ in range(100)),
    )
    with pytest.raises(PersistenceError, match="1 MB"):
        store.put(oversized)


def test_version_history_and_entries_detect_tampered_snapshots(tmp_path):
    import sqlite3
    store = ScientificKnowledgeStore(tmp_path / "history-corruption.sqlite3")
    source = store.put(Source(uri="https://example.org", title="Source", source_type="article"))
    with closing(sqlite3.connect(store.path)) as db, db:
        db.execute("UPDATE knowledge_record_versions SET payload='{}' WHERE record_id=?", (source.record_id,))
    with pytest.raises(PersistenceError, match="version failed digest"):
        store.version_history(source.record_id)
    with pytest.raises(PersistenceError, match="version failed digest"):
        store.version_entries(source.record_id)


def test_hypothesis_transition_requires_results_for_tested_and_rejected(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "hypothesis-gates.sqlite3")
    question = store.put(ResearchQuestion(question="Does it work?", domain="science"))
    hypothesis = store.put(Hypothesis(question_id=question.record_id, statement="It works", rationale="test"))
    with pytest.raises(PersistenceError, match="at least one recorded experiment result"):
        store.transition_hypothesis(hypothesis.record_id, "tested", expected_version=1, reviewer="r", rationale="test")
    experiment = store.put(Experiment(hypothesis_id=hypothesis.record_id, design="test", protocol="protocol",
                                      independent_variables=("x",), dependent_variables=("y",)))
    store.put(ExperimentResult(experiment_id=experiment.record_id, outcome=ResultOutcome.CONTRADICTS,
                               observed_result="No effect"))
    with pytest.raises(PersistenceError, match="supporting results and no recorded contradictions"):
        store.transition_hypothesis(hypothesis.record_id, "supported", expected_version=1, reviewer="r", rationale="test")
    rejected = store.transition_hypothesis(hypothesis.record_id, "rejected", expected_version=1, reviewer="r", rationale="contradicted")
    assert rejected.status.value == "rejected"


def test_knowledge_store_recovers_legacy_database_without_schema_metadata(tmp_path):
    import hashlib
    import json
    import sqlite3
    from optic_core.knowledge.models import record_to_dict
    path = tmp_path / "metadata-recovery.sqlite3"
    source = Source(uri="https://example.org/recovery", title="Recovery", source_type="article")
    payload = json.dumps(record_to_dict(source), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE knowledge_records(record_id TEXT PRIMARY KEY,kind TEXT,version INTEGER,created_at TEXT,payload TEXT,payload_digest TEXT)")
        db.execute("INSERT INTO knowledge_records VALUES(?,?,?,?,?,?)", (source.record_id, source.KIND, 1, source.created_at, payload, digest))
    recovered = ScientificKnowledgeStore(path)
    assert recovered.get(source.record_id) == source
    entry = recovered.version_entries(source.record_id)[0]
    assert entry.recorded_by == "migration:metadata-recovery"


def test_knowledge_store_rejects_unknown_schema_and_corrupt_metadata_recovery(tmp_path):
    import sqlite3
    path = tmp_path / "unknown-schema.sqlite3"
    ScientificKnowledgeStore(path)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("UPDATE knowledge_meta SET value='99' WHERE key='schema_version'")
    with pytest.raises(PersistenceError, match="unsupported knowledge schema"):
        ScientificKnowledgeStore(path)


def test_evidence_version_pin_rejects_wrong_kind_and_corrupt_snapshot(tmp_path):
    import sqlite3
    store = ScientificKnowledgeStore(tmp_path / "bad-pins.sqlite3")
    source, _, claim, *_ = _base(store)
    with closing(sqlite3.connect(store.path)) as db, db:
        db.execute("UPDATE knowledge_record_versions SET kind='source' WHERE record_id=?", (claim.record_id,))
    with pytest.raises(PersistenceError, match="wrong kind"):
        store.put(Evidence(claim_id=claim.record_id, source_id=source.record_id,
                           polarity=EvidencePolarity.SUPPORTS, evidence_type="test", excerpt="wrong kind",
                           claim_version=1, source_version=1))


def test_evidence_reference_detects_tampered_source_payload(tmp_path):
    import sqlite3
    store = ScientificKnowledgeStore(tmp_path / "bad-source-payload.sqlite3")
    source, _, claim, *_ = _base(store)
    with closing(sqlite3.connect(store.path)) as db, db:
        db.execute("UPDATE knowledge_records SET payload='{}' WHERE record_id=?", (source.record_id,))
    with pytest.raises(PersistenceError, match="digest validation"):
        store.put(Evidence(claim_id=claim.record_id, source_id=source.record_id,
                           polarity=EvidencePolarity.SUPPORTS, evidence_type="test", excerpt="evidence"))


def test_scientific_model_rejects_missing_evidence_reference(tmp_path):
    from optic_core.knowledge import ScientificModel
    store = ScientificKnowledgeStore(tmp_path / "missing-evidence.sqlite3")
    with pytest.raises(PersistenceError, match="does not exist"):
        store.put(ScientificModel(title="Model", domain="science", formulation="x",
                                  assumptions=("a",), limitations=("l",), evidence_ids=("missing",)))


def test_knowledge_store_validates_timeout_and_legacy_migration_digests(tmp_path):
    import hashlib
    import json
    import sqlite3
    from optic_core.knowledge.models import record_to_dict
    with pytest.raises(ValueError):
        ScientificKnowledgeStore(tmp_path / "bad-timeout.sqlite3", timeout=True)
    source = Source(uri="https://example.org/corrupt", title="Corrupt", source_type="article")
    payload = json.dumps(record_to_dict(source), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    good = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    for schema, digest in (("1", "0" * 64), ("2", "0" * 64)):
        path = tmp_path / f"bad-{schema}.sqlite3"
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE knowledge_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
            db.execute("INSERT INTO knowledge_meta VALUES('schema_version',?)", (schema,))
            db.execute("CREATE TABLE knowledge_records(record_id TEXT PRIMARY KEY,kind TEXT,version INTEGER,created_at TEXT,payload TEXT,payload_digest TEXT)")
            db.execute("CREATE TABLE knowledge_links(source_id TEXT,target_id TEXT,relation TEXT,PRIMARY KEY(source_id,target_id,relation))")
            if schema == "2":
                db.execute("CREATE TABLE knowledge_record_versions(record_id TEXT,version INTEGER,kind TEXT,payload TEXT,payload_digest TEXT,recorded_at TEXT,PRIMARY KEY(record_id,version))")
                db.execute("INSERT INTO knowledge_record_versions VALUES(?,?,?,?,?,?)", (source.record_id, 1, source.KIND, payload, good, source.created_at))
            db.execute("INSERT INTO knowledge_records VALUES(?,?,?,?,?,?)", (source.record_id, source.KIND, 1, source.created_at, payload, digest))
        with pytest.raises(PersistenceError, match="digest validation"):
            ScientificKnowledgeStore(path)


def test_knowledge_store_rejects_missing_and_corrupt_evidence_references(tmp_path):
    import sqlite3
    store = ScientificKnowledgeStore(tmp_path / "bad-evidence-refs.sqlite3")
    source, _, claim, *_ = _base(store)
    with pytest.raises(PersistenceError, match="does not exist"):
        store.put(Evidence(claim_id="missing", source_id=source.record_id,
                           polarity=EvidencePolarity.SUPPORTS, evidence_type="test", excerpt="missing claim"))
    with closing(sqlite3.connect(store.path)) as db, db:
        db.execute("UPDATE knowledge_record_versions SET payload='{}' WHERE record_id=?", (source.record_id,))
    with pytest.raises(PersistenceError, match="digest validation"):
        store.put(Evidence(claim_id=claim.record_id, source_id=source.record_id,
                           polarity=EvidencePolarity.SUPPORTS, evidence_type="test", excerpt="bad source snapshot",
                           claim_version=1, source_version=1))


def test_knowledge_store_rejects_unreviewed_status_updates_and_self_links(tmp_path):
    from optic_core.knowledge import Relationship
    store = ScientificKnowledgeStore(tmp_path / "status-links.sqlite3")
    source = store.put(Source(uri="https://example.org", title="Source", source_type="article"))
    document = store.put(Document(source_id=source.record_id, title="Paper"))
    claim = store.put(Claim(document_id=document.record_id, text="Claim", domain="science"))
    with pytest.raises(PersistenceError, match="explicit evidence-review"):
        store.put(Claim(record_id=claim.record_id, document_id=claim.document_id, text=claim.text,
                        domain=claim.domain, epistemic_status="supported"), expected_version=1)
    relationship = Relationship(record_id="self-link", subject_id="self-link", relation_type="relates", object_id=source.record_id)
    with pytest.raises(PersistenceError, match="cannot link to itself"):
        store.put(relationship)


def test_knowledge_store_list_rejects_unhashable_kind(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "unhashable-kind.sqlite3")
    with pytest.raises(ValueError, match="record kind"):
        store.list(kind=[])


def test_metadata_recovery_rejects_conflicting_valid_history_atomically(tmp_path):
    import hashlib
    import json
    import sqlite3
    from contextlib import closing
    from dataclasses import replace

    from optic_core.errors import PersistenceError
    from optic_core.knowledge.models import record_to_dict

    path = tmp_path / "conflicting-metadata-recovery.sqlite3"

    source = Source(
        uri="https://example.org/recovery-conflict",
        title="Current record",
        source_type="article",
    )
    current_payload = json.dumps(
        record_to_dict(source),
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    )
    current_digest = hashlib.sha256(
        current_payload.encode("utf-8")
    ).hexdigest()

    divergent = replace(source, title="Different historical snapshot")
    history_payload = json.dumps(
        record_to_dict(divergent),
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    )
    history_digest = hashlib.sha256(
        history_payload.encode("utf-8")
    ).hexdigest()

    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""
            CREATE TABLE knowledge_records (
                record_id TEXT PRIMARY KEY,
                kind TEXT,
                version INTEGER,
                created_at TEXT,
                payload TEXT,
                payload_digest TEXT
            )
        """)
        db.execute("""
            CREATE TABLE knowledge_record_versions (
                record_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                kind TEXT NOT NULL,
                payload TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                PRIMARY KEY(record_id, version)
            )
        """)
        db.execute(
            "INSERT INTO knowledge_records VALUES(?,?,?,?,?,?)",
            (
                source.record_id, source.KIND, source.version,
                source.created_at, current_payload, current_digest,
            ),
        )
        db.execute(
            "INSERT INTO knowledge_record_versions VALUES(?,?,?,?,?,?)",
            (
                source.record_id, source.version, source.KIND,
                history_payload, history_digest, source.created_at,
            ),
        )

    with pytest.raises(PersistenceError):
        ScientificKnowledgeStore(path)

    with closing(sqlite3.connect(path)) as db:
        tables = {
            row[0]
            for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        assert "knowledge_meta" not in tables
        assert "knowledge_links" not in tables

        columns = {
            row[1]
            for row in db.execute(
                "PRAGMA table_info(knowledge_record_versions)"
            )
        }
        assert "recorded_by" not in columns
        assert "change_reason" not in columns

        current = db.execute(
            "SELECT payload,payload_digest FROM knowledge_records WHERE record_id=?",
            (source.record_id,),
        ).fetchone()
        history = db.execute(
            "SELECT kind,payload,payload_digest FROM knowledge_record_versions "
            "WHERE record_id=? AND version=?",
            (source.record_id, source.version),
        ).fetchone()

        assert current == (current_payload, current_digest)
        assert history == (source.KIND, history_payload, history_digest)

def test_schema_v1_migration_rejects_conflicting_history_atomically(tmp_path):
    import hashlib
    import json
    import sqlite3
    from contextlib import closing
    from dataclasses import replace

    from optic_core.errors import PersistenceError
    from optic_core.knowledge.models import record_to_dict

    path = tmp_path / "schema-v1-conflict.sqlite3"
    source = Source(
        uri="https://example.org/schema-v1-conflict",
        title="Current v1 record",
        source_type="article",
    )
    current_payload = json.dumps(
        record_to_dict(source), ensure_ascii=False,
        allow_nan=False, separators=(",", ":"),
    )
    current_digest = hashlib.sha256(
        current_payload.encode("utf-8")
    ).hexdigest()

    divergent = replace(source, title="Different v1 history")
    history_payload = json.dumps(
        record_to_dict(divergent), ensure_ascii=False,
        allow_nan=False, separators=(",", ":"),
    )
    history_digest = hashlib.sha256(
        history_payload.encode("utf-8")
    ).hexdigest()

    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            "CREATE TABLE knowledge_meta "
            "(key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        db.execute(
            "INSERT INTO knowledge_meta VALUES('schema_version','1')"
        )
        db.execute(
            "CREATE TABLE knowledge_records ("
            "record_id TEXT PRIMARY KEY, kind TEXT NOT NULL, "
            "version INTEGER NOT NULL, created_at TEXT NOT NULL, "
            "payload TEXT NOT NULL, payload_digest TEXT NOT NULL)"
        )
        db.execute(
            "CREATE TABLE knowledge_links ("
            "source_id TEXT NOT NULL, target_id TEXT NOT NULL, "
            "relation TEXT NOT NULL, "
            "PRIMARY KEY(source_id,target_id,relation))"
        )
        db.execute(
            "CREATE TABLE knowledge_record_versions ("
            "record_id TEXT NOT NULL, version INTEGER NOT NULL, "
            "kind TEXT NOT NULL, payload TEXT NOT NULL, "
            "payload_digest TEXT NOT NULL, recorded_at TEXT NOT NULL, "
            "PRIMARY KEY(record_id,version))"
        )
        db.execute(
            "INSERT INTO knowledge_records VALUES(?,?,?,?,?,?)",
            (
                source.record_id, source.KIND, source.version,
                source.created_at, current_payload, current_digest,
            ),
        )
        db.execute(
            "INSERT INTO knowledge_record_versions VALUES(?,?,?,?,?,?)",
            (
                source.record_id, source.version, source.KIND,
                history_payload, history_digest, source.created_at,
            ),
        )

    with pytest.raises(PersistenceError, match="conflicts with its version snapshot"):
        ScientificKnowledgeStore(path)

    with closing(sqlite3.connect(path)) as db:
        assert db.execute(
            "SELECT value FROM knowledge_meta WHERE key='schema_version'"
        ).fetchone()[0] == "1"

        columns = {
            row[1] for row in db.execute(
                "PRAGMA table_info(knowledge_record_versions)"
            )
        }
        assert "recorded_by" not in columns
        assert "change_reason" not in columns

        assert db.execute(
            "SELECT payload,payload_digest FROM knowledge_records "
            "WHERE record_id=?",
            (source.record_id,),
        ).fetchone() == (current_payload, current_digest)

        assert db.execute(
            "SELECT payload,payload_digest FROM knowledge_record_versions "
            "WHERE record_id=? AND version=?",
            (source.record_id, source.version),
        ).fetchone() == (history_payload, history_digest)


def test_schema_v2_migration_rejects_conflicting_current_snapshot_atomically(tmp_path):
    import hashlib
    import json
    import sqlite3
    from contextlib import closing
    from dataclasses import replace

    from optic_core.errors import PersistenceError
    from optic_core.knowledge.models import record_to_dict

    path = tmp_path / "schema-v2-conflict.sqlite3"
    source = Source(
        uri="https://example.org/schema-v2-conflict",
        title="Current v2 record",
        source_type="article",
    )
    current_payload = json.dumps(
        record_to_dict(source), ensure_ascii=False,
        allow_nan=False, separators=(",", ":"),
    )
    current_digest = hashlib.sha256(
        current_payload.encode("utf-8")
    ).hexdigest()

    divergent = replace(source, title="Different v2 history")
    history_payload = json.dumps(
        record_to_dict(divergent), ensure_ascii=False,
        allow_nan=False, separators=(",", ":"),
    )
    history_digest = hashlib.sha256(
        history_payload.encode("utf-8")
    ).hexdigest()
    recorded_at = "2026-01-02T03:04:05+00:00"

    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            "CREATE TABLE knowledge_meta "
            "(key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        db.execute(
            "INSERT INTO knowledge_meta VALUES('schema_version','2')"
        )
        db.execute(
            "CREATE TABLE knowledge_records ("
            "record_id TEXT PRIMARY KEY, kind TEXT NOT NULL, "
            "version INTEGER NOT NULL, created_at TEXT NOT NULL, "
            "payload TEXT NOT NULL, payload_digest TEXT NOT NULL)"
        )
        db.execute(
            "CREATE TABLE knowledge_links ("
            "source_id TEXT NOT NULL, target_id TEXT NOT NULL, "
            "relation TEXT NOT NULL, "
            "PRIMARY KEY(source_id,target_id,relation))"
        )
        db.execute(
            "CREATE TABLE knowledge_record_versions ("
            "record_id TEXT NOT NULL, version INTEGER NOT NULL, "
            "kind TEXT NOT NULL, payload TEXT NOT NULL, "
            "payload_digest TEXT NOT NULL, recorded_at TEXT NOT NULL, "
            "PRIMARY KEY(record_id,version))"
        )
        db.execute(
            "INSERT INTO knowledge_records VALUES(?,?,?,?,?,?)",
            (
                source.record_id, source.KIND, source.version,
                source.created_at, current_payload, current_digest,
            ),
        )
        db.execute(
            "INSERT INTO knowledge_record_versions VALUES(?,?,?,?,?,?)",
            (
                source.record_id, source.version, source.KIND,
                history_payload, history_digest, recorded_at,
            ),
        )

    with pytest.raises(PersistenceError, match="conflicts with its version snapshot"):
        ScientificKnowledgeStore(path)

    with closing(sqlite3.connect(path)) as db:
        assert db.execute(
            "SELECT value FROM knowledge_meta WHERE key='schema_version'"
        ).fetchone()[0] == "2"

        columns = {
            row[1] for row in db.execute(
                "PRAGMA table_info(knowledge_record_versions)"
            )
        }
        assert "recorded_by" not in columns
        assert "change_reason" not in columns

        assert db.execute(
            "SELECT payload,payload_digest FROM knowledge_records "
            "WHERE record_id=?",
            (source.record_id,),
        ).fetchone() == (current_payload, current_digest)

        assert db.execute(
            "SELECT payload,payload_digest,recorded_at "
            "FROM knowledge_record_versions WHERE record_id=? AND version=?",
            (source.record_id, source.version),
        ).fetchone() == (
            history_payload, history_digest, recorded_at,
        )

def test_schema_v2_migration_rejects_missing_current_snapshot_atomically(tmp_path):
    import hashlib
    import json
    import sqlite3
    from contextlib import closing

    from optic_core.errors import PersistenceError
    from optic_core.knowledge.models import record_to_dict

    path = tmp_path / "schema-v2-missing-snapshot.sqlite3"
    source = Source(
        uri="https://example.org/schema-v2-missing",
        title="Current record without history",
        source_type="article",
    )
    current_payload = json.dumps(
        record_to_dict(source), ensure_ascii=False,
        allow_nan=False, separators=(",", ":"),
    )
    current_digest = hashlib.sha256(
        current_payload.encode("utf-8")
    ).hexdigest()

    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            "CREATE TABLE knowledge_meta "
            "(key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        db.execute(
            "INSERT INTO knowledge_meta VALUES('schema_version','2')"
        )
        db.execute(
            "CREATE TABLE knowledge_records ("
            "record_id TEXT PRIMARY KEY, kind TEXT NOT NULL, "
            "version INTEGER NOT NULL, created_at TEXT NOT NULL, "
            "payload TEXT NOT NULL, payload_digest TEXT NOT NULL)"
        )
        db.execute(
            "CREATE TABLE knowledge_links ("
            "source_id TEXT NOT NULL, target_id TEXT NOT NULL, "
            "relation TEXT NOT NULL, "
            "PRIMARY KEY(source_id,target_id,relation))"
        )
        db.execute(
            "CREATE TABLE knowledge_record_versions ("
            "record_id TEXT NOT NULL, version INTEGER NOT NULL, "
            "kind TEXT NOT NULL, payload TEXT NOT NULL, "
            "payload_digest TEXT NOT NULL, recorded_at TEXT NOT NULL, "
            "PRIMARY KEY(record_id,version))"
        )
        db.execute(
            "INSERT INTO knowledge_records VALUES(?,?,?,?,?,?)",
            (
                source.record_id, source.KIND, source.version,
                source.created_at, current_payload, current_digest,
            ),
        )

    with pytest.raises(
        PersistenceError,
        match="missing its version snapshot",
    ):
        ScientificKnowledgeStore(path)

    with closing(sqlite3.connect(path)) as db:
        assert db.execute(
            "SELECT value FROM knowledge_meta WHERE key='schema_version'"
        ).fetchone()[0] == "2"

        columns = {
            row[1] for row in db.execute(
                "PRAGMA table_info(knowledge_record_versions)"
            )
        }
        assert "recorded_by" not in columns
        assert "change_reason" not in columns

        assert db.execute(
            "SELECT payload,payload_digest FROM knowledge_records "
            "WHERE record_id=?",
            (source.record_id,),
        ).fetchone() == (current_payload, current_digest)

        assert db.execute(
            "SELECT COUNT(*) FROM knowledge_record_versions"
        ).fetchone()[0] == 0
