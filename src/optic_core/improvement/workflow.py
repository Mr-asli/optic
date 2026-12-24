"""Constructive capability workflow with explicit human authorization and rollback metadata."""
from __future__ import annotations

from threading import RLock
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from .evaluation import evaluate_improvement
from .models import (
    Capability, EvaluationEvidence, ImprovementDecision, ImprovementProposal,
    ImprovementProblem, OperatorCandidate, SystemStructure,
)


@dataclass(frozen=True, slots=True)
class RegistryEvent:
    action: str
    capability_id: str
    version: int
    reviewer: str
    occurred_at: str


class CapabilityRegistry:
    """Append-only capability versions with an active pointer and explicit rollback."""
    def __init__(self) -> None:
        self._versions: dict[str, list[Capability]] = {}
        self._active: dict[str, int] = {}
        self._audit: list[RegistryEvent] = []
        self._lock = RLock()

    def _commit_validated(self, capability: Capability) -> None:
        """Internal commit used only after ConstructiveIntelligenceWorkflow review."""
        if not isinstance(capability, Capability):
            raise TypeError("capability must be a Capability")
        with self._lock:
            versions = self._versions.setdefault(capability.capability_id, [])
            expected = len(versions) + 1
            if capability.version != expected:
                raise ValueError(f"capability version must be {expected}")
            versions.append(capability)
            self._active[capability.capability_id] = capability.version
            self._audit.append(RegistryEvent("promote", capability.capability_id, capability.version,
                                             capability.approved_by, datetime.now(timezone.utc).isoformat(timespec="seconds")))

    def active(self, capability_id: str) -> Capability:
        with self._lock:
            versions = self._versions.get(capability_id)
            active_version = self._active.get(capability_id)
            if not versions or active_version is None:
                raise KeyError(f"capability is not registered: {capability_id}")
            return versions[active_version - 1]

    def rollback(self, capability_id: str, target_version: int, *, approved_by: str) -> Capability:
        if not isinstance(approved_by, str) or not approved_by.strip():
            raise ValueError("rollback requires a human reviewer")
        with self._lock:
            versions = self._versions.get(capability_id)
            if not versions or isinstance(target_version, bool) or not isinstance(target_version, int) or not 1 <= target_version <= len(versions):
                raise ValueError("rollback target version does not exist")
            previous = self._active.get(capability_id)
            self._active[capability_id] = target_version
            self._audit.append(RegistryEvent(f"rollback:{previous}", capability_id, target_version,
                                             approved_by, datetime.now(timezone.utc).isoformat(timespec="seconds")))
            return versions[target_version - 1]

    def history(self, capability_id: str) -> tuple[Capability, ...]:
        with self._lock:
            return tuple(self._versions.get(capability_id, ()))

    def audit_events(self) -> tuple[RegistryEvent, ...]:
        with self._lock:
            return tuple(self._audit)


class ConstructiveIntelligenceWorkflow:
    """Problem → Structure → Operator → Experiment → Capability.

    This workflow evaluates externally executed candidate artifacts. It does not
    execute untrusted generated code or alter production source automatically.
    """
    def __init__(self, registry: CapabilityRegistry | None = None) -> None:
        self.registry = registry or CapabilityRegistry()
        self._proposals: dict[str, ImprovementProposal] = {}
        self._decisions: dict[str, ImprovementDecision] = {}
        self._lock = RLock()

    def propose(self, problem: ImprovementProblem, structure: SystemStructure,
                operator: OperatorCandidate) -> ImprovementProposal:
        proposal = ImprovementProposal(problem, structure, operator)
        with self._lock:
            self._proposals[proposal.proposal_id] = proposal
        return proposal

    def evaluate(self, proposal_id: str, evidence: EvaluationEvidence, *,
                 objective_directions: dict[str, str], minimum_delta: float = 0.01) -> ImprovementDecision:
        with self._lock:
            proposal = self._proposals.get(proposal_id)
        if proposal is None:
            raise KeyError(f"unknown improvement proposal: {proposal_id}")
        decision = evaluate_improvement(proposal, evidence,
                                        objective_directions=objective_directions,
                                        minimum_delta=minimum_delta)
        with self._lock:
            self._proposals[proposal_id] = replace(proposal, status="accepted" if decision.accepted else "rejected")
            self._decisions[proposal_id] = decision
        return decision

    def promote(self, proposal_id: str, evidence: EvaluationEvidence,
                decision: ImprovementDecision, *, approved_by: str,
                rollback_ref: str) -> Capability:
        if not isinstance(decision, ImprovementDecision) or not decision.accepted:
            raise PermissionError("only an accepted evidence decision may be promoted")
        if not isinstance(approved_by, str) or not approved_by.strip():
            raise PermissionError("human authorization is required for capability promotion")
        if not isinstance(rollback_ref, str) or not rollback_ref.strip():
            raise ValueError("rollback_ref is required")
        with self._lock:
            proposal = self._proposals.get(proposal_id)
        if proposal is None:
            raise KeyError(f"unknown improvement proposal: {proposal_id}")
        if decision.proposal_id != proposal_id:
            raise ValueError("decision belongs to a different improvement proposal")
        with self._lock:
            evaluated_decision = self._decisions.get(proposal_id)
        if evaluated_decision is None or evaluated_decision != decision:
            raise PermissionError("promotion requires the exact decision returned by this workflow's evaluate step")
        if evidence.fingerprint != decision.evidence_fingerprint:
            raise ValueError("decision evidence fingerprint does not match the supplied evidence")
        previous = self.registry.history(proposal.operator.operator_id)
        if previous and previous[-1].evidence_fingerprint == evidence.fingerprint:
            raise ValueError("the same evaluation evidence has already been promoted")
        capability = Capability(
            name=proposal.operator.name,
            description=proposal.operator.description,
            version=len(previous) + 1,
            evidence_fingerprint=evidence.fingerprint,
            approved_by=approved_by,
            rollback_ref=rollback_ref,
            capability_id=proposal.operator.operator_id,
        )
        self.registry._commit_validated(capability)
        return capability
