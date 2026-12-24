from __future__ import annotations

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
    source, document, claim, evidence, question, hypothesis = _base(store)
    assert store.get(source.record_id) == source
    assert store.get(evidence.record_id) == evidence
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
    with sqlite3.connect(path) as db:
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
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT value FROM knowledge_meta WHERE key='schema_version'").fetchone()[0] == "2"


def test_record_from_dict_does_not_mutate_caller_mapping():
    from optic_core.knowledge.models import record_from_dict, record_to_dict

    source = Source(uri="https://example.org", title="A", source_type="article")
    payload = record_to_dict(source)
    payload["metadata"] = {}
    result = record_from_dict("source", payload)
    assert isinstance(result, Source)
    assert isinstance(payload["metadata"], dict)
