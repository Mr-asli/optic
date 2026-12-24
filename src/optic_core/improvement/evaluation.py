"""Evidence-based candidate/baseline comparison with explicit promotion gates."""
from __future__ import annotations

import math
from typing import Mapping

from .models import EvaluationEvidence, ImprovementDecision, ImprovementProposal


def evaluate_improvement(
    proposal: ImprovementProposal,
    evidence: EvaluationEvidence,
    *,
    objective_directions: Mapping[str, str],
    minimum_delta: float = 0.01,
    min_runs: int = 3,
    min_samples: int = 20,
    min_generalization: float = 0.8,
    min_robustness: float = 0.8,
) -> ImprovementDecision:
    if not isinstance(proposal, ImprovementProposal) or not isinstance(evidence, EvaluationEvidence):
        raise TypeError("proposal and evidence have invalid types")
    if not isinstance(objective_directions, Mapping) or not objective_directions:
        raise ValueError("objective_directions must define at least one metric")
    if isinstance(minimum_delta, bool) or not isinstance(minimum_delta, (int, float)) or not math.isfinite(minimum_delta) or minimum_delta < 0:
        raise ValueError("minimum_delta must be finite and non-negative")
    for name, count in (("min_runs", min_runs), ("min_samples", min_samples)):
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise ValueError(f"{name} must be a positive integer")
    for name, score in (("min_generalization", min_generalization), ("min_robustness", min_robustness)):
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score) or not 0 <= score <= 1:
            raise ValueError(f"{name} must be finite and between zero and one")

    reasons: list[str] = []
    deltas: dict[str, float] = {}
    if evidence.benchmark_dataset_digest != proposal.problem.evaluation_dataset_digest:
        reasons.append("Benchmark dataset digest does not match the proposal's declared dataset.")
    if evidence.run_count < min_runs or len(evidence.trial_ids) < min_runs:
        reasons.append(f"Insufficient unique evaluation repetitions: {len(evidence.trial_ids)} < {min_runs}.")
    if evidence.sample_count < min_samples:
        reasons.append(f"Insufficient evaluation samples: {evidence.sample_count} < {min_samples}.")
    if evidence.failure_count != 0:
        reasons.append(f"Candidate evaluation had {evidence.failure_count} failure(s).")
    if not evidence.security_passed:
        reasons.append("Security validation did not pass.")
    if not evidence.compatibility_passed:
        reasons.append("Compatibility validation did not pass.")
    if not evidence.test_suite_passed:
        reasons.append("Required test suite did not pass.")
    if evidence.generalization_score < min_generalization:
        reasons.append("Generalization score is below the promotion threshold.")
    if evidence.robustness_score < min_robustness:
        reasons.append("Robustness score is below the promotion threshold.")
    if proposal.problem.baseline_metric not in objective_directions:
        reasons.append("Primary baseline metric has no declared optimization direction.")

    for metric, direction in objective_directions.items():
        if not isinstance(metric, str) or not metric.strip():
            raise ValueError("objective metric names must be non-empty text")
        if direction not in {"maximize", "minimize"}:
            raise ValueError(f"invalid objective direction for {metric!r}")
        if metric not in evidence.baseline_metrics or metric not in evidence.candidate_metrics:
            reasons.append(f"Metric {metric!r} is missing from baseline or candidate evidence.")
            continue
        baseline = evidence.baseline_metrics[metric]
        candidate = evidence.candidate_metrics[metric]
        delta = candidate - baseline
        deltas[metric] = delta
        improvement = delta if direction == "maximize" else -delta
        if improvement < -minimum_delta:
            reasons.append(f"Metric {metric!r} regressed beyond the permitted tolerance.")
        if metric == proposal.problem.baseline_metric and improvement < minimum_delta:
            reasons.append(f"Primary metric {metric!r} did not meet the minimum improvement threshold.")

    accepted = not reasons
    if accepted:
        reasons.append("All declared evidence gates passed; human authorization is still required for promotion.")
    return ImprovementDecision(accepted, tuple(reasons), deltas, evidence.fingerprint, proposal.proposal_id)
