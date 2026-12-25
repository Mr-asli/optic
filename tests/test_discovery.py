from __future__ import annotations

from optic_core.discovery import DiscoveryPipeline
from optic_core.knowledge import (
    Claim, Document, Evidence, EvidencePolarity, Experiment, ExperimentResult,
    Hypothesis, ResearchQuestion, ResultOutcome, Source, ScientificKnowledgeStore,
)


def test_discovery_pipeline_executes_eight_stages_and_integrates_results(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    source = Source(uri="https://example.org/study", title="Study", source_type="paper")
    document = Document(source_id=source.record_id, title="Study", abstract="Study abstract")
    claim = Claim(document_id=document.record_id, text="X increases Y under condition Z.", domain="neuroscience")
    evidence = Evidence(claim_id=claim.record_id, source_id=source.record_id,
                        polarity=EvidencePolarity.SUPPORTS, evidence_type="observational",
                        excerpt="Observed in dataset A.", strength=0.6)
    question = ResearchQuestion(question="Does X increase Y?", domain="neuroscience")
    hypothesis = Hypothesis(question_id=question.record_id, statement="X increases Y.",
                            rationale="Explicit candidate.", equations=("x * 2",))
    experiment = Experiment(hypothesis_id=hypothesis.record_id, design="Controlled comparison",
                            protocol="Compare treatment and control groups.", independent_variables=("X",),
                            dependent_variables=("Y",), controls=("baseline",), outcome_metric="mean Y")
    result = ExperimentResult(experiment_id=experiment.record_id, outcome=ResultOutcome.SUPPORTS,
                              observed_result="Treatment group exceeded control under the specified protocol.",
                              measured_value=2.0, uncertainty=0.1, replicate_id="rep-1")
    report = DiscoveryPipeline(store).run("Does X increase Y?", [
        source, document, claim, evidence, question, hypothesis, experiment, result,
    ])
    assert len(report.stages) == 8
    assert [stage.stage_number for stage in report.stages] == list(range(1, 9))
    stored = store.get(hypothesis.record_id)
    assert isinstance(stored, Hypothesis)
    assert stored.status.value == "supported"
    assert any("not independent replication" in entry["rationale"] for entry in stored.metadata["status_history"])
    assert store.integrity_check()


def test_question_reformulation_is_candidate_only(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    question = ResearchQuestion(question="Is sleep associated with memory?", domain="neuroscience")
    report = DiscoveryPipeline(store).run(question.question, [question])
    hypotheses = store.list(kind="hypothesis")
    assert len(hypotheses) == 1
    assert hypotheses[0].status.value == "candidate"
    assert "no evidence" in hypotheses[0].rationale
    assert report.overall_status == "completed_with_gaps"


def test_pipeline_is_idempotent_and_does_not_downgrade_supported_hypothesis(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    source = Source(uri="https://example.org", title="Source", source_type="paper")
    question = ResearchQuestion(question="Does A affect B?", domain="science")
    hypothesis = Hypothesis(question_id=question.record_id, statement="A affects B.", rationale="Supplied.")
    experiment = Experiment(hypothesis_id=hypothesis.record_id, design="Test", protocol="Protocol",
                            independent_variables=("A",), dependent_variables=("B",))
    result = ExperimentResult(experiment_id=experiment.record_id, outcome=ResultOutcome.SUPPORTS,
                              observed_result="Positive result.")
    records = [source, question, hypothesis, experiment, result]
    pipeline = DiscoveryPipeline(store)
    pipeline.run("Does A affect B?", records)
    stored = store.get(hypothesis.record_id)
    assert stored.status.value == "supported"
    second = pipeline.run("Does A affect B?", records)
    assert store.get(hypothesis.record_id).status.value == "supported"
    assert second.knowledge_records_written == 0


def test_explicit_hypothesis_prevents_duplicate_rule_generated_candidate(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    question = ResearchQuestion(question="Does X increase Y?", domain="science")
    hypothesis = Hypothesis(question_id=question.record_id, statement="X increases Y.", rationale="Supplied by reviewer.")
    DiscoveryPipeline(store).run(question.question, [question, hypothesis])
    stored = [item for item in store.list(kind="hypothesis") if item.question_id == question.record_id]
    assert len(stored) == 1


def test_pipeline_marks_mixed_results_as_contested(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    question = ResearchQuestion(question="Does A affect B?", domain="science")
    hypothesis = Hypothesis(question_id=question.record_id, statement="A affects B.", rationale="Candidate.")
    experiment_a = Experiment(hypothesis_id=hypothesis.record_id, design="Test A", protocol="Protocol A",
                              independent_variables=("A",), dependent_variables=("B",))
    experiment_b = Experiment(hypothesis_id=hypothesis.record_id, design="Test B", protocol="Protocol B",
                              independent_variables=("A",), dependent_variables=("B",))
    result_a = ExperimentResult(experiment_id=experiment_a.record_id, outcome=ResultOutcome.SUPPORTS,
                                observed_result="Positive finding.", replicate_id="rep-a")
    result_b = ExperimentResult(experiment_id=experiment_b.record_id, outcome=ResultOutcome.CONTRADICTS,
                                observed_result="Contradictory finding.", replicate_id="rep-b")
    DiscoveryPipeline(store).run(question.question, [question, hypothesis, experiment_a, experiment_b, result_a, result_b])
    assert store.get(hypothesis.record_id).status.value == "contested"



def test_pipeline_preserves_existing_hypothesis_review_history(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "knowledge.sqlite3")
    question = ResearchQuestion(question="Does A affect B?", domain="science")
    history = [{"from": "candidate", "to": "candidate", "reviewer": "reviewer",
                "rationale": "Candidate reviewed; no promotion."}]
    hypothesis = Hypothesis(
        question_id=question.record_id, statement="A affects B.", rationale="Supplied.",
        metadata={"status_history": history},
    )
    store.put(question)
    store.put(hypothesis)
    incoming = Hypothesis(
        record_id=hypothesis.record_id, created_at=hypothesis.created_at,
        question_id=question.record_id, statement=hypothesis.statement,
        rationale=hypothesis.rationale,
    )

    assert DiscoveryPipeline(store)._persist(incoming) is False
    persisted = store.get(hypothesis.record_id)
    assert persisted.status.value == "candidate"
    assert persisted.metadata["status_history"] == tuple(history)


def test_discovery_pipeline_rejects_unbounded_or_invalid_inputs(tmp_path):
    import pytest
    pipeline = DiscoveryPipeline(ScientificKnowledgeStore(tmp_path / "input-validation.sqlite3"))
    for question, records in (("", []), ("q", ["bad"]), ("q" * 10_001, [])):
        with pytest.raises(ValueError):
            pipeline.run(question, records)
    with pytest.raises(ValueError, match="10000"):
        pipeline.run("question", (Source(uri=f"https://example.org/{i}", title="S", source_type="paper") for i in range(10_001)))
    with pytest.raises(TypeError):
        DiscoveryPipeline(object())


def test_discovery_pipeline_marks_unparsed_questions_and_invalid_equations(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "gaps.sqlite3")
    pipeline = DiscoveryPipeline(store)
    question = ResearchQuestion(question="What is the nature of intelligence?", domain="cognition")
    report = pipeline.run(question.question, [question])
    assert report.overall_status == "completed_with_gaps"
    assert report.stages[2].status == "completed_with_gaps"
    assert report.stages[3].status == "completed_with_gaps"
    invalid_question = ResearchQuestion(question="Does X affect Y?", domain="science")
    hypothesis = Hypothesis(question_id=invalid_question.record_id, statement="Unsafe", rationale="Candidate", equations=("__import__('os')",))
    invalid_report = pipeline.run(invalid_question.question, [invalid_question, hypothesis])
    assert invalid_report.stages[4].status == "completed_with_gaps"
    assert store.get(hypothesis.record_id).status.value == "candidate"


def test_discovery_pipeline_handles_inconclusive_and_rejected_results(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "outcomes.sqlite3")
    question = ResearchQuestion(question="Does A affect B?", domain="science")
    hypothesis = Hypothesis(question_id=question.record_id, statement="A affects B", rationale="Candidate")
    experiment = Experiment(hypothesis_id=hypothesis.record_id, design="Test", protocol="Protocol",
                            independent_variables=("A",), dependent_variables=("B",))
    inconclusive = ExperimentResult(experiment_id=experiment.record_id, outcome=ResultOutcome.INCONCLUSIVE,
                                    observed_result="No clear effect")
    pipeline = DiscoveryPipeline(store)
    pipeline.run(question.question, [question, hypothesis, experiment, inconclusive])
    assert store.get(hypothesis.record_id).status.value == "tested"

    question2 = ResearchQuestion(question="Does C affect D?", domain="science")
    hypothesis2 = Hypothesis(question_id=question2.record_id, statement="C affects D", rationale="Candidate")
    experiment2 = Experiment(hypothesis_id=hypothesis2.record_id, design="Test", protocol="Protocol",
                             independent_variables=("C",), dependent_variables=("D",))
    negative = ExperimentResult(experiment_id=experiment2.record_id, outcome=ResultOutcome.CONTRADICTS,
                                observed_result="Contradicted")
    pipeline.run(question2.question, [question2, hypothesis2, experiment2, negative])
    assert store.get(hypothesis2.record_id).status.value == "rejected"


def test_discovery_pipeline_requires_two_independent_experiments_for_validation(tmp_path):
    store = ScientificKnowledgeStore(tmp_path / "validation.sqlite3")
    question = ResearchQuestion(question="Does A increase B?", domain="science")
    hypothesis = Hypothesis(question_id=question.record_id, statement="A increases B", rationale="Candidate")
    experiments = [Experiment(hypothesis_id=hypothesis.record_id, design=f"Test {i}", protocol="Protocol",
                              independent_variables=("A",), dependent_variables=("B",)) for i in range(2)]
    results = [ExperimentResult(experiment_id=experiment.record_id, outcome=ResultOutcome.SUPPORTS,
                                observed_result="Positive", replicate_id=f"rep-{i}") for i, experiment in enumerate(experiments)]
    report = DiscoveryPipeline(store).run(question.question, [question, hypothesis, *experiments, *results])
    assert store.get(hypothesis.record_id).status.value == "validated"
    assert report.stages[6].status == "completed"
