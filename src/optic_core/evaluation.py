"""Small deterministic smoke-evaluation contracts; not an AGI benchmark."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .adapters.base import ModelAdapter
from .contracts import ModelRequest

@dataclass(frozen=True, slots=True)
class EvaluationCase:
    case_id: str
    prompt: str
    required_phrases: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.case_id, str) or not self.case_id.strip():
            raise ValueError("evaluation case ID must be non-empty text")
        if not isinstance(self.prompt, str) or not self.prompt.strip():
            raise ValueError("evaluation case prompt must be non-empty text")
        if (not isinstance(self.required_phrases, (tuple, list)) or not self.required_phrases
                or any(not isinstance(phrase, str) or not phrase.strip() for phrase in self.required_phrases)):
            raise ValueError("evaluation cases require non-empty expected phrases")
        if len(self.required_phrases) > 20:
            raise ValueError("evaluation cases cannot contain more than 20 expected phrases")
        if isinstance(self.required_phrases, list):
            object.__setattr__(self, "required_phrases", tuple(self.required_phrases))

@dataclass(frozen=True, slots=True)
class EvaluationResult:
    case_id: str
    passed: bool
    missing_phrases: tuple[str, ...]

def evaluate_adapter(adapter: ModelAdapter, cases: Iterable[EvaluationCase]) -> list[EvaluationResult]:
    """Run deterministic phrase-presence checks; outputs are not quality judgments."""
    results = []
    seen_ids: set[str] = set()
    for case in cases:
        if len(results) >= 500:
            raise ValueError("evaluation suite cannot exceed 500 cases")
        if not isinstance(case, EvaluationCase):
            raise ValueError("evaluation suite accepts EvaluationCase instances only")
        if case.case_id in seen_ids:
            raise ValueError(f"duplicate evaluation case ID: {case.case_id}")
        seen_ids.add(case.case_id)
        response = adapter.complete(ModelRequest(task_id=f"evaluation:{case.case_id}", prompt=case.prompt))
        content = response.content.casefold()
        missing = tuple(phrase for phrase in case.required_phrases if phrase.casefold() not in content)
        results.append(EvaluationResult(case_id=case.case_id, passed=not missing, missing_phrases=missing))
    return results
