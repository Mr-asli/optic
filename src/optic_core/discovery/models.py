"""Auditable outputs of the staged scientific discovery workflow."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
import uuid


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True, slots=True)
class StageReport:
    stage_number: int
    stage_name: str
    status: str
    input_count: int
    output_count: int
    details: tuple[str, ...] = ()
    completed_at: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.stage_number, bool) or self.stage_number not in range(1, 9):
            raise ValueError("stage_number must be between 1 and 8")
        if self.status not in {"completed", "completed_with_gaps", "failed"}:
            raise ValueError("invalid stage status")
        if self.input_count < 0 or self.output_count < 0:
            raise ValueError("stage counts cannot be negative")
        if not self.completed_at:
            object.__setattr__(self, "completed_at", _now())


@dataclass(frozen=True, slots=True)
class DiscoveryReport:
    run_id: str
    question: str
    stages: tuple[StageReport, ...]
    created_at: str
    knowledge_records_written: int
    overall_status: str

    @classmethod
    def create(cls, question: str, stages: tuple[StageReport, ...], records_written: int,
               status: str) -> "DiscoveryReport":
        return cls(str(uuid.uuid4()), question, stages, _now(), records_written, status)

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id, "question": self.question, "created_at": self.created_at,
            "knowledge_records_written": self.knowledge_records_written,
            "overall_status": self.overall_status,
            "stages": [{"stage_number": s.stage_number, "stage_name": s.stage_name,
                        "status": s.status, "input_count": s.input_count,
                        "output_count": s.output_count, "details": list(s.details),
                        "completed_at": s.completed_at} for s in self.stages],
        }
