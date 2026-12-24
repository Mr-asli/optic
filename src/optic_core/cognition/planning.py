"""Dependency-aware plan construction with cycle and budget validation."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable
import math
from itertools import islice


@dataclass(frozen=True, slots=True)
class PlanStep:
    step_id: str
    description: str
    depends_on: tuple[str, ...] = ()
    estimated_cost: float = 1.0

    def __post_init__(self) -> None:
        if not isinstance(self.step_id, str) or not self.step_id.strip():
            raise ValueError("step_id is required")
        if not isinstance(self.description, str) or not self.description.strip():
            raise ValueError("description is required")
        if not isinstance(self.depends_on, (tuple, list)) or any(not isinstance(x, str) or not x for x in self.depends_on):
            raise ValueError("depends_on must be a sequence of step IDs")
        object.__setattr__(self, "depends_on", tuple(self.depends_on))
        if isinstance(self.estimated_cost, bool) or not isinstance(self.estimated_cost, (int, float)) or not math.isfinite(self.estimated_cost) or self.estimated_cost < 0:
            raise ValueError("estimated_cost must be non-negative")


@dataclass(frozen=True, slots=True)
class ExecutionPlan:
    ordered_steps: tuple[PlanStep, ...]
    total_estimated_cost: float


class PlanBuilder:
    def build(self, steps: Iterable[PlanStep], *, budget: float) -> ExecutionPlan:
        items = tuple(islice(iter(steps), 10_001))
        if len(items) > 10_000 or any(not isinstance(step, PlanStep) for step in items):
            raise ValueError("plan must contain at most 10000 PlanStep records")
        if isinstance(budget, bool) or not isinstance(budget, (int, float)) or not math.isfinite(budget) or budget < 0:
            raise ValueError("budget must be non-negative")
        by_id = {step.step_id: step for step in items}
        if len(by_id) != len(items):
            raise ValueError("plan step IDs must be unique")
        for step in items:
            missing = set(step.depends_on) - by_id.keys()
            if missing:
                raise ValueError(f"step {step.step_id!r} depends on unknown steps: {sorted(missing)}")
        indegree = {key: len(step.depends_on) for key, step in by_id.items()}
        successors = {key: [] for key in by_id}
        for step in items:
            for parent in step.depends_on:
                successors[parent].append(step.step_id)
        ready = sorted(key for key, degree in indegree.items() if degree == 0)
        ordered: list[PlanStep] = []
        while ready:
            current = ready.pop(0)
            ordered.append(by_id[current])
            for child in sorted(successors[current]):
                indegree[child] -= 1
                if indegree[child] == 0:
                    ready.append(child)
                    ready.sort()
        if len(ordered) != len(items):
            raise ValueError("plan contains a dependency cycle")
        total = sum(step.estimated_cost for step in ordered)
        if total > budget:
            raise ValueError(f"plan estimated cost {total} exceeds budget {budget}")
        return ExecutionPlan(tuple(ordered), total)
