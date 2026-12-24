# Integrated Cognition Baseline

The `optic_core.cognition` package composes deterministic, inspectable primitives. Its purpose is to make information flow and uncertainty visible; it is not a claim of human-like cognition, consciousness or AGI.

| Component | 0.5.0 behavior |
|---|---|
| Perception | Normalizes a source-attributed `Observation`; metadata is bounded, JSON-compatible and frozen. |
| World model | Stores candidate subject/predicate/object facts with source and observation IDs; opposing facts are retained and both become conflicted. |
| Reasoning | Applies explicitly registered predicate rules and returns an `Inference` with premise ID and source provenance. Conflicted facts are skipped. |
| Planning | Topologically orders dependency-linked `PlanStep` records; rejects unknown dependencies, cycles and plans over budget. |
| Metacognition | Computes an explicitly named heuristic for evidence coverage, source diversity and contradictions. It is not a calibrated probability. |
| Learning | Append-only feedback ledger with bounded reward and summary metrics. It records learning signals; it does not train model weights. |
| Abstraction | Derives exact shared feature intersections. It does not claim semantic similarity or latent concept learning. |
| Operators | Executes registered host functions by exact allow-list name, with JSON input bounds and required-field checks. No dynamic code evaluation is used. |
| Coordinator | Integrates observation, world-model update, deterministic rules and heuristic review into one cycle. |

## Example

```python
from optic_core.cognition import (
    CognitiveCoordinator, Observation, Rule, RuleReasoner,
)

reasoner = RuleReasoner([Rule("observed-property", "observed", "is_related_to")])
coordinator = CognitiveCoordinator(reasoner=reasoner)
result = coordinator.process(
    Observation("A source reports B", source_id="source:example"),
    subject="A", predicate="observed", object_value="B", confidence=0.25,
)
print(result.inferences)
print(result.confidence_assessment.method)  # transparent_heuristic_v1
```

## Limitations and future work

These components do not provide multimodal perception, learned world-model dynamics, calibrated epistemic uncertainty, neural learning, semantic abstraction, autonomous goal formation or long-horizon planning. The current coordinator is an integration baseline; broader cognition must be demonstrated by task-level tests, out-of-distribution evaluation, robustness checks and comparisons with simpler baselines.
