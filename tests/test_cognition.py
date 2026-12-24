from __future__ import annotations

import pytest

from optic_core.cognition import (
    CognitiveCoordinator, FeedbackEvent, LearningLedger, Observation,
    PlanBuilder, PlanStep, Rule, RuleReasoner,
    WorldFact, WorldModel, assess_confidence, default_numeric_operators,
    derive_abstraction,
)


def test_perception_freezes_nested_metadata():
    metadata = {"context": {"labels": ["paper", "memory"]}}
    observation = Observation("A finding", "source-1", metadata=metadata)
    metadata["context"]["labels"].append("mutated")
    assert observation.metadata["context"]["labels"] == ("paper", "memory")
    with pytest.raises(TypeError):
        observation.metadata["context"]["other"] = "no"


def test_world_model_preserves_conflicting_facts():
    world = WorldModel()
    world.add(WorldFact("A", "has_property", "yes", ("source-1",), ("obs-1",), 0.6))
    world.add(WorldFact("A", "has_property", "no", ("source-2",), ("obs-2",), 0.7))
    facts = world.query(subject="A")
    assert {fact.status.value for fact in facts} == {"conflicted"}
    assert {fact.object for fact in facts} == {"yes", "no"}


def test_rule_reasoner_skips_conflicted_facts_and_returns_provenance():
    reasoner = RuleReasoner([Rule("property-rule", "has_property", "is_related")])
    clean = WorldFact("A", "has_property", "B", ("source-1",), ("obs-1",), 0.8)
    conflict = WorldFact("C", "has_property", "D", ("source-2",), ("obs-2",), 0.7, status="conflicted")
    inferences = reasoner.infer((clean, conflict))
    assert len(inferences) == 1
    assert inferences[0].conclusion == "A is_related B"
    assert inferences[0].provenance_source_ids == ("source-1",)


def test_planner_sorts_dependencies_and_detects_cycles():
    plan = PlanBuilder().build((PlanStep("b", "Second", ("a",), 2), PlanStep("a", "First", (), 1)), budget=3)
    assert [step.step_id for step in plan.ordered_steps] == ["a", "b"]
    with pytest.raises(ValueError, match="cycle"):
        PlanBuilder().build((PlanStep("a", "A", ("b",)), PlanStep("b", "B", ("a",))), budget=10)
    with pytest.raises(ValueError, match="exceeds budget"):
        PlanBuilder().build((PlanStep("a", "A", (), 2),), budget=1)


def test_metacognition_is_explicit_heuristic():
    facts = (WorldFact("A", "p", "x", ("s1",), ("o1",), 0.6),
             WorldFact("A", "p", "y", ("s2",), ("o2",), 0.7, status="conflicted"))
    assessment = assess_confidence(facts)
    assert assessment.method == "transparent_heuristic_v1"
    assert assessment.contradiction_count == 1
    assert assessment.independent_source_count == 2


def test_learning_ledger_is_append_only_and_summarizes_feedback():
    ledger = LearningLedger(max_events=2)
    event = FeedbackEvent("task-1", "correct", 1.0, "digest")
    ledger.append(event)
    ledger.append(event)
    ledger.append(FeedbackEvent("task-2", "partial", 0.5))
    assert ledger.summary() == {"events": 2, "mean_reward": 0.75, "unique_tasks": 2}
    with pytest.raises(OverflowError):
        ledger.append(FeedbackEvent("task-3", "bad", 0.0))


def test_abstraction_uses_exact_shared_features_not_semantic_similarity():
    abstraction = derive_abstraction({"a": ("memory", "retrieval"), "b": ("retrieval", "memory", "learning")})
    assert abstraction.common_features == ("memory", "retrieval")
    assert abstraction.method == "exact_feature_intersection"
    with pytest.raises(ValueError):
        derive_abstraction({"a": ("memory",), "b": ("planning",)})


def test_operator_registry_is_allowlisted_and_validates_inputs():
    operators = default_numeric_operators()
    assert operators.execute("add", {"left": 2, "right": 3}) == 5
    with pytest.raises(KeyError):
        operators.execute("arbitrary", {})
    with pytest.raises(ZeroDivisionError):
        operators.execute("divide", {"left": 1, "right": 0})
    with pytest.raises(ValueError):
        operators.execute("add", {"left": float("nan"), "right": 2})


def test_cognitive_coordinator_integrates_perception_world_model_and_reasoning():
    reasoner = RuleReasoner([Rule("r1", "observed", "is_associated")])
    coordinator = CognitiveCoordinator(reasoner=reasoner)
    result = coordinator.process(Observation("A is observed", "source-1"), subject="A",
                                 predicate="observed", object_value="B", confidence=0.4)
    assert result.inferences[0].conclusion == "A is_associated B"
    assert result.confidence_assessment.evidence_count == 1
