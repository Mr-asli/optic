"""Typed, provider-independent contracts used across the cognitive baseline."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any, Mapping
from types import MappingProxyType
import hashlib
import json
import math

from .errors import ContractError

MAX_MODEL_RESPONSE_CHARS = 2_000_000
MAX_METADATA_CHARS = 1_000_000


def _freeze_json(value: Any) -> Any:
    """Validate JSON-compatible data and recursively detach it from caller mutation."""
    try:
        encoded = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    except (TypeError, ValueError, RecursionError) as exc:
        raise ContractError("metadata must contain finite JSON-compatible values") from exc
    if len(encoded) > MAX_METADATA_CHARS:
        raise ContractError("metadata exceeds the configured size limit")
    def freeze(item: Any) -> Any:
        if isinstance(item, dict):
            if any(not isinstance(key, str) for key in item):
                raise ContractError("metadata object keys must be strings")
            return MappingProxyType({key: freeze(nested) for key, nested in item.items()})
        if isinstance(item, list):
            return tuple(freeze(nested) for nested in item)
        if isinstance(item, float) and not math.isfinite(item):
            raise ContractError("metadata numbers must be finite")
        if item is None or isinstance(item, (str, int, float, bool)):
            return item
        raise ContractError("metadata contains an unsupported value")
    return freeze(value)


def json_compatible(value: Any) -> Any:
    """Return ordinary mutable JSON values from recursively immutable contract data."""
    if isinstance(value, Mapping):
        return {key: json_compatible(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [json_compatible(item) for item in value]
    return value


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class TaskStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class TaskRequest:
    task_id: str
    prompt: str = field(repr=False)
    context: tuple[str, ...] = field(default=(), repr=False)
    metadata: Mapping[str, Any] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            raise ContractError("task_id must be non-empty text")
        if not isinstance(self.prompt, str) or not self.prompt.strip():
            raise ContractError("prompt must be non-empty text")
        if not isinstance(self.context, (tuple, list)) or any(not isinstance(part, str) for part in self.context):
            raise ContractError("context entries must be strings")
        if not isinstance(self.metadata, Mapping) or any(not isinstance(key, str) for key in self.metadata):
            raise ContractError("task metadata must be a string-keyed mapping")
        object.__setattr__(self, "metadata", _freeze_json(dict(self.metadata)))
        if isinstance(self.context, list):
            object.__setattr__(self, "context", tuple(self.context))


@dataclass(frozen=True, slots=True)
class ModelRequest:
    task_id: str
    prompt: str = field(repr=False)
    context: tuple[str, ...] = field(default=(), repr=False)
    metadata: Mapping[str, Any] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            raise ContractError("model request task_id must be non-empty text")
        if not isinstance(self.prompt, str) or not self.prompt.strip():
            raise ContractError("model request prompt must be non-empty text")
        if not isinstance(self.context, (tuple, list)) or any(not isinstance(part, str) for part in self.context):
            raise ContractError("model request context entries must be strings")
        if not isinstance(self.metadata, Mapping) or any(not isinstance(key, str) for key in self.metadata):
            raise ContractError("model request metadata must be a string-keyed mapping")
        object.__setattr__(self, "metadata", _freeze_json(dict(self.metadata)))
        if isinstance(self.context, list):
            object.__setattr__(self, "context", tuple(self.context))


@dataclass(frozen=True, slots=True)
class ModelResponse:
    content: str = field(repr=False)
    provider: str
    model: str
    finish_reason: str = "stop"
    usage: Mapping[str, int] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        if not isinstance(self.content, str):
            raise ContractError("model response content must be text")
        if len(self.content) > MAX_MODEL_RESPONSE_CHARS:
            raise ContractError("model response exceeds the 2,000,000-character safety limit")
        if not isinstance(self.provider, str) or not self.provider.strip() or not isinstance(self.model, str) or not self.model.strip():
            raise ContractError("provider and model identifiers are required")
        if not isinstance(self.finish_reason, str) or not self.finish_reason.strip():
            raise ContractError("finish_reason must be non-empty text")
        if not isinstance(self.usage, Mapping) or any(not isinstance(v, int) or isinstance(v, bool) or v < 0 for v in self.usage.values()):
            raise ContractError("usage values must be non-negative integers")
        if not isinstance(self.metadata, Mapping) or any(not isinstance(key, str) for key in self.metadata):
            raise ContractError("model response metadata must be a string-keyed mapping")
        object.__setattr__(self, "usage", _freeze_json(dict(self.usage)))
        object.__setattr__(self, "metadata", _freeze_json(dict(self.metadata)))


@dataclass(frozen=True, slots=True)
class TaskResult:
    task_id: str
    status: TaskStatus
    response: ModelResponse | None = field(default=None, repr=False)
    error_code: str | None = None
    error_message: str | None = None
    started_at: str = field(default_factory=utc_now)
    finished_at: str = field(default_factory=utc_now)


@dataclass(frozen=True, slots=True)
class MemoryRecord:
    record_id: str
    content: str = field(repr=False)
    source: str
    created_at: str = field(default_factory=utc_now)
    tags: tuple[str, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        if any(not isinstance(value, str) or not value.strip() for value in (self.record_id, self.content, self.source)):
            raise ContractError("record_id, content, and source must be non-empty text")
        if not isinstance(self.tags, (tuple, list)) or any(not isinstance(tag, str) or not tag.strip() for tag in self.tags):
            raise ContractError("memory tags must be non-empty strings")
        if not isinstance(self.metadata, Mapping) or any(not isinstance(key, str) for key in self.metadata):
            raise ContractError("memory metadata must be a string-keyed mapping")
        if isinstance(self.tags, list):
            object.__setattr__(self, "tags", tuple(self.tags))
        object.__setattr__(self, "metadata", _freeze_json(dict(self.metadata)))

    @property
    def content_digest(self) -> str:
        normalized = " ".join(self.content.casefold().split())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class DreamProposal:
    proposal_id: str
    source_record_ids: tuple[str, ...]
    hypothesis: str
    rationale: str
    created_at: str = field(default_factory=utc_now)
    status: str = "candidate"

    def __post_init__(self) -> None:
        if not isinstance(self.proposal_id, str) or not self.proposal_id.strip():
            raise ContractError("dream proposal ID must be non-empty text")
        if not isinstance(self.hypothesis, str) or not self.hypothesis.strip():
            raise ContractError("dream proposal hypothesis must be non-empty text")
        if not isinstance(self.source_record_ids, (tuple, list)) or len(self.source_record_ids) < 2:
            raise ContractError("a dream proposal requires at least two source records")
        if any(not isinstance(item, str) or not item.strip() for item in self.source_record_ids):
            raise ContractError("dream proposal source IDs must be non-empty text")
        if isinstance(self.source_record_ids, list):
            object.__setattr__(self, "source_record_ids", tuple(self.source_record_ids))
        if len(set(self.source_record_ids)) != len(self.source_record_ids):
            raise ContractError("dream proposal source record IDs must be unique")
        if not isinstance(self.rationale, str) or not self.rationale.strip():
            raise ContractError("dream proposal rationale must be non-empty text")
        if self.status != "candidate":
            raise ContractError("dream proposals must remain candidates until reviewed")
