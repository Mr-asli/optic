"""Append-only feedback ledger; records learning signals without claiming model training."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
import uuid
import math


@dataclass(frozen=True, slots=True)
class FeedbackEvent:
    task_id: str
    outcome: str
    reward: float
    context_digest: str = ""
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))

    def __post_init__(self) -> None:
        for name in ("task_id", "outcome", "event_id"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.reward, bool) or not isinstance(self.reward, (int, float)) or not math.isfinite(self.reward) or not 0 <= self.reward <= 1:
            raise ValueError("reward must be between zero and one")
        if not isinstance(self.context_digest, str) or len(self.context_digest) > 256:
            raise ValueError("context_digest must be bounded text")


class LearningLedger:
    def __init__(self, *, max_events: int = 100_000) -> None:
        if isinstance(max_events, bool) or not isinstance(max_events, int) or not 1 <= max_events <= 1_000_000:
            raise ValueError("max_events must be between 1 and 1000000")
        self.max_events = max_events
        self._events: list[FeedbackEvent] = []
        self._ids: set[str] = set()
        self._lock = RLock()

    def append(self, event: FeedbackEvent) -> None:
        if not isinstance(event, FeedbackEvent):
            raise TypeError("event must be a FeedbackEvent")
        with self._lock:
            if event.event_id in self._ids:
                existing = next(item for item in self._events if item.event_id == event.event_id)
                if existing != event:
                    raise ValueError("feedback event ID conflict")
                return
            if len(self._events) >= self.max_events:
                raise OverflowError("learning ledger reached its configured event limit")
            self._events.append(event)
            self._ids.add(event.event_id)

    def summary(self, *, task_id: str | None = None) -> dict[str, float | int]:
        with self._lock:
            events = tuple(self._events)
        if task_id is not None:
            events = tuple(item for item in events if item.task_id == task_id)
        return {"events": len(events), "mean_reward": sum(item.reward for item in events) / len(events) if events else 0.0,
                "unique_tasks": len({item.task_id for item in events})}

    def events(self) -> tuple[FeedbackEvent, ...]:
        with self._lock:
            return tuple(self._events)
