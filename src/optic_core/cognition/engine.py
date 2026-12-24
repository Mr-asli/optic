"""Deterministic integrated cognitive cycle over observations and explicit rules."""
from __future__ import annotations

from dataclasses import dataclass

from .metacognition import ConfidenceAssessment, assess_confidence
from .perception import Observation
from .reasoning import Inference, RuleReasoner
from .world_model import WorldFact, WorldModel


@dataclass(frozen=True, slots=True)
class CognitiveCycleResult:
    observation_id: str
    fact: WorldFact
    inferences: tuple[Inference, ...]
    confidence_assessment: ConfidenceAssessment


class CognitiveCoordinator:
    """Coordinate ingestion, world-model update, deterministic inference, and review."""
    def __init__(self, world_model: WorldModel | None = None, reasoner: RuleReasoner | None = None) -> None:
        self.world_model = world_model or WorldModel()
        self.reasoner = reasoner or RuleReasoner()

    def process(self, observation: Observation, *, subject: str, predicate: str,
                object_value: str, confidence: float = 0.25) -> CognitiveCycleResult:
        fact = self.world_model.integrate_observation(observation, subject=subject,
                                                      predicate=predicate, object_value=object_value,
                                                      confidence=confidence)
        facts = self.world_model.query(subject=subject, predicate=predicate)
        inferences = self.reasoner.infer(facts)
        assessment = assess_confidence(facts)
        return CognitiveCycleResult(observation.observation_id, fact, inferences, assessment)
