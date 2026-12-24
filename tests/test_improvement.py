from __future__ import annotations

import pytest

from optic_core.improvement import (
    CapabilityRegistry, ConstructiveIntelligenceWorkflow, EvaluationEvidence,
    ImprovementProblem, OperatorCandidate, SystemStructure,
)


def _proposal(workflow):
    problem = ImprovementProblem("Improve retrieval precision", "precision", "dataset-sha256:abc")
    structure = SystemStructure("Add a reranking component", ("retrieval",), ("Candidate set is bounded",),
                                ("Retriever interface v1", "Ranker interface v1"))
    operator = OperatorCandidate("reranker-v1", "Candidate reranker", "artifact://candidate-1", "tests://reranker")
    return workflow.propose(problem, structure, operator)


def _evidence():
    return EvaluationEvidence(
        baseline_metrics={"precision": 0.70, "latency_ms": 100},
        candidate_metrics={"precision": 0.78, "latency_ms": 95},
        run_count=5, trial_ids=("run-1", "run-2", "run-3", "run-4", "run-5"),
        sample_count=100, generalization_score=0.91, robustness_score=0.93,
        failure_count=0, security_passed=True, compatibility_passed=True, test_suite_passed=True,
        benchmark_dataset_digest="dataset-sha256:abc", environment_fingerprint="python313-linux",
        evaluator_version="eval-v1",
    )


def test_evidence_gates_allow_promotion_only_after_repeated_validated_benchmarks():
    workflow = ConstructiveIntelligenceWorkflow()
    proposal = _proposal(workflow)
    evidence = _evidence()
    decision = workflow.evaluate(proposal.proposal_id, evidence,
                                 objective_directions={"precision": "maximize", "latency_ms": "minimize"})
    assert decision.accepted
    capability = workflow.promote(proposal.proposal_id, evidence, decision,
                                  approved_by="human-reviewer", rollback_ref="release:v0.4.0")
    assert capability.version == 1
    assert workflow.registry.active(capability.capability_id) == capability


def test_missing_security_or_generalization_evidence_blocks_promotion():
    workflow = ConstructiveIntelligenceWorkflow()
    proposal = _proposal(workflow)
    evidence = EvaluationEvidence(
        baseline_metrics={"precision": 0.70}, candidate_metrics={"precision": 0.85},
        run_count=5, trial_ids=("bad-run-1", "bad-run-2", "bad-run-3", "bad-run-4", "bad-run-5"),
        sample_count=100, generalization_score=0.4, robustness_score=0.9,
        failure_count=0, security_passed=False, compatibility_passed=True, test_suite_passed=True,
        benchmark_dataset_digest="dataset-sha256:abc", environment_fingerprint="env", evaluator_version="v1")
    decision = workflow.evaluate(proposal.proposal_id, evidence, objective_directions={"precision": "maximize"})
    assert not decision.accepted
    with pytest.raises(PermissionError):
        workflow.promote(proposal.proposal_id, evidence, decision, approved_by="human", rollback_ref="v0.4.0")


def test_promotion_requires_human_authorization_and_matching_decision():
    workflow = ConstructiveIntelligenceWorkflow()
    proposal_a = _proposal(workflow)
    proposal_b = _proposal(workflow)
    evidence = _evidence()
    decision = workflow.evaluate(proposal_a.proposal_id, evidence,
                                 objective_directions={"precision": "maximize", "latency_ms": "minimize"})
    with pytest.raises(ValueError, match="different"):
        workflow.promote(proposal_b.proposal_id, evidence, decision, approved_by="reviewer", rollback_ref="v0.4.0")
    with pytest.raises(PermissionError):
        workflow.promote(proposal_a.proposal_id, evidence, decision, approved_by="", rollback_ref="v0.4.0")


def test_registry_can_roll_back_to_an_existing_capability_version():
    registry = CapabilityRegistry()
    from optic_core.improvement import Capability
    first = Capability("search", "v1", 1, "fingerprint-1", "reviewer", "commit-0", capability_id="search")
    second = Capability("search", "v2", 2, "fingerprint-2", "reviewer", "commit-1", capability_id="search")
    registry._commit_validated(first)
    registry._commit_validated(second)
    assert registry.active("search").version == 2
    assert registry.rollback("search", 1, approved_by="reviewer").version == 1
    assert registry.active("search").version == 1
    assert [event.action for event in registry.audit_events()] == ["promote", "promote", "rollback:2"]


def test_forged_decision_cannot_bypass_workflow_evaluation():
    from optic_core.improvement import ImprovementDecision
    workflow = ConstructiveIntelligenceWorkflow()
    proposal = _proposal(workflow)
    evidence = _evidence()
    forged = ImprovementDecision(True, ("forged",), {"precision": 0.1}, evidence.fingerprint, proposal.proposal_id)
    with pytest.raises(PermissionError, match="exact decision"):
        workflow.promote(proposal.proposal_id, evidence, forged, approved_by="reviewer", rollback_ref="v0.4.0")
