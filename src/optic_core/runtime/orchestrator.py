"""Minimal, inspectable task orchestrator with explicit failure results."""
from __future__ import annotations

import logging
from ..adapters.base import ModelAdapter
from ..contracts import ModelRequest, ModelResponse, TaskRequest, TaskResult, TaskStatus, utc_now
from ..memory.wake import WakeMemory

logger = logging.getLogger(__name__)

class Orchestrator:
    def __init__(self, adapter: ModelAdapter, *, max_context_chars: int = 24_000,
                 wake_memory: WakeMemory | None = None) -> None:
        if isinstance(max_context_chars, bool) or not isinstance(max_context_chars, int) or max_context_chars < 1:
            raise ValueError("max_context_chars must be positive")
        self.adapter = adapter
        self.max_context_chars = max_context_chars
        self.wake_memory = wake_memory

    def execute(self, task: TaskRequest) -> TaskResult:
        started = utc_now()
        context = []
        if self.wake_memory is not None:
            context.extend(record.content for record in self.wake_memory.snapshot())
        context.extend(task.context)
        context_chars = sum(map(len, context))
        drop_count = 0
        while drop_count < len(context) and len(task.prompt) + context_chars > self.max_context_chars:
            context_chars -= len(context[drop_count])
            drop_count += 1
        if drop_count:
            context = context[drop_count:]
        if len(task.prompt) + context_chars > self.max_context_chars:
            return TaskResult(task_id=task.task_id, status=TaskStatus.FAILED,
                              error_code="context_limit_exceeded",
                              error_message="Prompt and context exceed the configured character budget.",
                              started_at=started, finished_at=utc_now())
        try:
            response = self.adapter.complete(ModelRequest(
                task_id=task.task_id, prompt=task.prompt, context=tuple(context), metadata=task.metadata
            ))
            if not isinstance(response, ModelResponse):
                raise TypeError("model adapter must return a ModelResponse instance")
            return TaskResult(task_id=task.task_id, status=TaskStatus.SUCCEEDED, response=response,
                              started_at=started, finished_at=utc_now())
        except Exception as exc:  # Adapter boundary: normalize unexpected provider failures.
            logger.error("Model adapter failed for task %s (exception_type=%s)", task.task_id, type(exc).__name__)
            return TaskResult(task_id=task.task_id, status=TaskStatus.FAILED,
                              error_code=type(exc).__name__,
                              error_message="The model adapter failed; inspect protected application logs.",
                              started_at=started, finished_at=utc_now())
