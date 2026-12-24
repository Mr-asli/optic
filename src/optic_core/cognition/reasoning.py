"""Transparent deterministic rule application over candidate world facts."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable
import uuid
import math

from .world_model import FactStatus, WorldFact


@dataclass(frozen=True, slots=True)
class Rule:
    name: str
    premise_predicate: str
    conclusion_predicate: str
    confidence_factor: float = 1.0

    def __post_init__(self) -> None:
        for name in ("name", "premise_predicate", "conclusion_predicate"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.confidence_factor, bool) or not isinstance(self.confidence_factor, (int, float)) or not math.isfinite(self.confidence_factor) or not 0 <= self.confidence_factor <= 1:
            raise ValueError("confidence_factor must be between zero and one")


@dataclass(frozen=True, slots=True)
class Inference:
    rule_name: str
    premise_fact_id: str
    conclusion: str
    confidence_heuristic: float
    provenance_source_ids: tuple[str, ...]
    inference_id: str = ""

    def __post_init__(self) -> None:
        if not self.inference_id:
            object.__setattr__(self, "inference_id", str(uuid.uuid4()))
        if not isinstance(self.provenance_source_ids, (tuple, list)) or not self.provenance_source_ids:
            raise ValueError("inference must retain source provenance")
        object.__setattr__(self, "provenance_source_ids", tuple(self.provenance_source_ids))
        if isinstance(self.confidence_heuristic, bool) or not isinstance(self.confidence_heuristic, (int, float)) or not math.isfinite(self.confidence_heuristic) or not 0 <= self.confidence_heuristic <= 1:
            raise ValueError("confidence_heuristic must be finite and between zero and one")


class RuleReasoner:
    """Applies only explicit registered rules and labels results as inferences."""
    def __init__(self, rules: Iterable[Rule] = ()) -> None:
        self._rules: dict[str, Rule] = {}
        for rule in rules:
            self.add_rule(rule)

    def add_rule(self, rule: Rule) -> None:
        if not isinstance(rule, Rule):
            raise TypeError("rule must be a Rule")
        if rule.name in self._rules:
            raise ValueError(f"rule already registered: {rule.name}")
        self._rules[rule.name] = rule

    def infer(self, facts: Iterable[WorldFact]) -> tuple[Inference, ...]:
        items = tuple(facts)
        if len(items) > 100_000 or any(not isinstance(item, WorldFact) for item in items):
            raise ValueError("facts must be a bounded sequence of WorldFact records")
        output: list[Inference] = []
        for fact in items:
            if fact.status == FactStatus.CONFLICTED:
                continue
            for rule in self._rules.values():
                if fact.predicate.casefold() != rule.premise_predicate.casefold():
                    continue
                output.append(Inference(
                    rule_name=rule.name, premise_fact_id=fact.fact_id,
                    conclusion=f"{fact.subject} {rule.conclusion_predicate} {fact.object}",
                    confidence_heuristic=float(fact.confidence * rule.confidence_factor),
                    provenance_source_ids=fact.source_ids,
                ))
        return tuple(output)
