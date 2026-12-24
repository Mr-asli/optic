"""Typed artifacts for evidence-gated constructive capability development."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Mapping
import hashlib
import json
import math
import uuid


def _freeze_metrics(value: Mapping[str, float]) -> Mapping[str, float]:
    if not isinstance(value, Mapping) or not 1 <= len(value) <= 100:
        raise ValueError("metrics must contain between 1 and 100 named values")
    result: dict[str, float] = {}
    for key, number in value.items():
        if not isinstance(key, str) or not key.strip() or len(key) > 128:
            raise ValueError("metric names must be bounded non-empty text")
        if isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number):
            raise ValueError(f"metric {key!r} must be finite")
        result[key] = float(number)
    return MappingProxyType(result)


def _bounded(name: str, value: str, limit: int = 4_000) -> None:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{name} must be bounded non-empty text")


def _score(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be between zero and one")


@dataclass(frozen=True, slots=True)
class ImprovementProblem:
    description: str
    baseline_metric: str
    evaluation_dataset_digest: str
    problem_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    constraints: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("description", "baseline_metric", "evaluation_dataset_digest", "problem_id"):
            _bounded(name, getattr(self, name), 2_000)
        if len(self.evaluation_dataset_digest) > 256:
            raise ValueError("dataset digest is too long")
        if not isinstance(self.constraints, (tuple, list)) or len(self.constraints) > 100 or any(not isinstance(x, str) or not x.strip() for x in self.constraints):
            raise ValueError("constraints must be a bounded sequence of non-empty strings")
        object.__setattr__(self, "constraints", tuple(self.constraints))


@dataclass(frozen=True, slots=True)
class SystemStructure:
    description: str
    affected_components: tuple[str, ...]
    assumptions: tuple[str, ...]
    interfaces: tuple[str, ...]
    structure_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self) -> None:
        _bounded("description", self.description)
        _bounded("structure_id", self.structure_id, 256)
        for name in ("affected_components", "assumptions", "interfaces"):
            value = getattr(self, name)
            if not isinstance(value, (tuple, list)) or not value or len(value) > 100 or any(not isinstance(x, str) or not x.strip() for x in value):
                raise ValueError(f"{name} must be a non-empty bounded sequence of text")
            object.__setattr__(self, name, tuple(value))


@dataclass(frozen=True, slots=True)
class OperatorCandidate:
    name: str
    description: str
    implementation_ref: str
    test_plan_ref: str
    operator_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self) -> None:
        for name in ("name", "description", "implementation_ref", "test_plan_ref", "operator_id"):
            _bounded(name, getattr(self, name), 2_000)


@dataclass(frozen=True, slots=True)
class ImprovementProposal:
    problem: ImprovementProblem
    structure: SystemStructure
    operator: OperatorCandidate
    proposal_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: str = "proposed"

    def __post_init__(self) -> None:
        if not all((isinstance(self.problem, ImprovementProblem), isinstance(self.structure, SystemStructure), isinstance(self.operator, OperatorCandidate))):
            raise TypeError("proposal requires problem, structure, and operator records")
        _bounded("proposal_id", self.proposal_id, 256)
        if self.status not in {"proposed", "evaluated", "accepted", "rejected", "deferred"}:
            raise ValueError("invalid proposal status")


@dataclass(frozen=True, slots=True)
class EvaluationEvidence:
    baseline_metrics: Mapping[str, float]
    candidate_metrics: Mapping[str, float]
    run_count: int
    trial_ids: tuple[str, ...]
    sample_count: int
    generalization_score: float
    robustness_score: float
    failure_count: int
    security_passed: bool
    compatibility_passed: bool
    test_suite_passed: bool
    benchmark_dataset_digest: str
    environment_fingerprint: str
    evaluator_version: str
    evidence_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self) -> None:
        object.__setattr__(self, "baseline_metrics", _freeze_metrics(self.baseline_metrics))
        object.__setattr__(self, "candidate_metrics", _freeze_metrics(self.candidate_metrics))
        for name in ("run_count", "sample_count", "failure_count"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if not isinstance(self.trial_ids, (tuple, list)) or len(self.trial_ids) != self.run_count or any(not isinstance(x, str) or not x.strip() or len(x) > 256 for x in self.trial_ids):
            raise ValueError("trial_ids must contain one bounded identifier per evaluation run")
        if len(set(self.trial_ids)) != len(self.trial_ids):
            raise ValueError("trial_ids must be unique")
        object.__setattr__(self, "trial_ids", tuple(self.trial_ids))
        _score("generalization_score", self.generalization_score)
        _score("robustness_score", self.robustness_score)
        for name in ("benchmark_dataset_digest", "environment_fingerprint", "evaluator_version", "evidence_id"):
            _bounded(name, getattr(self, name), 256)
        if not all(isinstance(value, bool) for value in (self.security_passed, self.compatibility_passed, self.test_suite_passed)):
            raise ValueError("security, compatibility, and test results must be booleans")

    @property
    def fingerprint(self) -> str:
        payload = {
            "baseline": dict(self.baseline_metrics), "candidate": dict(self.candidate_metrics),
            "runs": self.run_count, "trial_ids": list(self.trial_ids), "samples": self.sample_count,
            "generalization": self.generalization_score, "robustness": self.robustness_score,
            "failures": self.failure_count, "security": self.security_passed,
            "compatibility": self.compatibility_passed, "tests": self.test_suite_passed,
            "dataset": self.benchmark_dataset_digest, "environment": self.environment_fingerprint,
            "evaluator": self.evaluator_version,
        }
        encoded = json.dumps(payload, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
        return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True, slots=True)
class ImprovementDecision:
    accepted: bool
    reasons: tuple[str, ...]
    metric_deltas: Mapping[str, float]
    evidence_fingerprint: str
    proposal_id: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "metric_deltas", _freeze_metrics(self.metric_deltas) if self.metric_deltas else MappingProxyType({}))
        object.__setattr__(self, "reasons", tuple(self.reasons))
        if not self.reasons:
            raise ValueError("decision must contain at least one reason")
        _bounded("evidence_fingerprint", self.evidence_fingerprint, 256)
        _bounded("proposal_id", self.proposal_id, 256)


@dataclass(frozen=True, slots=True)
class Capability:
    name: str
    description: str
    version: int
    evidence_fingerprint: str
    approved_by: str
    rollback_ref: str
    capability_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))

    def __post_init__(self) -> None:
        for name in ("name", "description", "evidence_fingerprint", "approved_by", "rollback_ref", "capability_id"):
            _bounded(name, getattr(self, name), 2_000)
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("capability version must be positive")
