"""Provenance-aware candidate facts and contradiction tracking."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
import math
from threading import RLock
import uuid

from .perception import Observation


class FactStatus(StrEnum):
    CANDIDATE = "candidate"
    CONFLICTED = "conflicted"
    REVIEWED = "reviewed"


@dataclass(frozen=True, slots=True)
class WorldFact:
    subject: str
    predicate: str
    object: str
    source_ids: tuple[str, ...]
    observation_ids: tuple[str, ...]
    confidence: float
    fact_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: FactStatus = FactStatus.CANDIDATE
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))

    def __post_init__(self) -> None:
        for name in ("subject", "predicate", "object", "fact_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > 2_000:
                raise ValueError(f"{name} must be bounded non-empty text")
        if not isinstance(self.source_ids, (tuple, list)) or not self.source_ids or any(not isinstance(x, str) or not x.strip() for x in self.source_ids):
            raise ValueError("world facts require non-empty source IDs")
        if not isinstance(self.observation_ids, (tuple, list)) or not self.observation_ids or any(not isinstance(x, str) or not x.strip() for x in self.observation_ids):
            raise ValueError("world facts require non-empty observation IDs")
        if len(set(self.source_ids)) != len(self.source_ids) or len(set(self.observation_ids)) != len(self.observation_ids):
            raise ValueError("fact provenance IDs must be unique")
        object.__setattr__(self, "source_ids", tuple(self.source_ids))
        object.__setattr__(self, "observation_ids", tuple(self.observation_ids))
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not math.isfinite(self.confidence) or not 0 <= self.confidence <= 1:
            raise ValueError("confidence must be finite and between zero and one")
        if not isinstance(self.created_at, str) or not self.created_at.strip():
            raise ValueError("created_at is required")
        object.__setattr__(self, "status", FactStatus(self.status))


class WorldModel:
    """Stores source-attributed facts; conflicts are preserved, never overwritten."""
    def __init__(self) -> None:
        self._facts: dict[str, WorldFact] = {}
        self._lock = RLock()

    def add(self, fact: WorldFact) -> WorldFact:
        if not isinstance(fact, WorldFact):
            raise TypeError("fact must be a WorldFact")
        with self._lock:
            if fact.fact_id in self._facts:
                if self._facts[fact.fact_id] != fact:
                    raise ValueError("fact ID already exists with different content")
                return self._facts[fact.fact_id]
            conflicts = [item for item in self._facts.values()
                         if item.subject.casefold() == fact.subject.casefold()
                         and item.predicate.casefold() == fact.predicate.casefold()
                         and item.object.casefold() != fact.object.casefold()]
            if conflicts:
                fact = WorldFact(fact.subject, fact.predicate, fact.object, fact.source_ids,
                                 fact.observation_ids, fact.confidence, fact.fact_id,
                                 FactStatus.CONFLICTED, fact.created_at)
                for existing in conflicts:
                    self._facts[existing.fact_id] = WorldFact(
                        existing.subject, existing.predicate, existing.object, existing.source_ids,
                        existing.observation_ids, existing.confidence, existing.fact_id,
                        FactStatus.CONFLICTED, existing.created_at)
            self._facts[fact.fact_id] = fact
            return fact

    def integrate_observation(self, observation: Observation, *, subject: str, predicate: str,
                              object_value: str, confidence: float = 0.25) -> WorldFact:
        if not isinstance(observation, Observation):
            raise TypeError("observation must be an Observation")
        return self.add(WorldFact(subject, predicate, object_value, (observation.source_id,),
                                  (observation.observation_id,), confidence))

    def query(self, *, subject: str | None = None, predicate: str | None = None) -> tuple[WorldFact, ...]:
        with self._lock:
            values = tuple(self._facts.values())
        return tuple(f for f in values
                     if (subject is None or f.subject.casefold() == subject.casefold())
                     and (predicate is None or f.predicate.casefold() == predicate.casefold()))

    def all_facts(self) -> tuple[WorldFact, ...]:
        return self.query()
