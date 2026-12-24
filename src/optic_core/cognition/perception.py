"""Input normalization for cognitive observations; inputs remain untrusted data."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Any, Mapping
import json
import math
import uuid


def _freeze(value: Any, depth: int = 0) -> Any:
    if depth > 16:
        raise ValueError("observation metadata nesting exceeds 16 levels")
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return value
    if isinstance(value, Mapping):
        if len(value) > 1_000:
            raise ValueError("observation metadata is too large")
        if any(not isinstance(key, str) or not key.strip() for key in value):
            raise ValueError("observation metadata keys must be non-empty strings")
        return MappingProxyType({k: _freeze(v, depth + 1) for k, v in value.items()})
    if isinstance(value, (tuple, list)):
        if len(value) > 1_000:
            raise ValueError("observation metadata sequence is too large")
        return tuple(_freeze(v, depth + 1) for v in value)
    raise ValueError("observation metadata must be JSON-compatible")


@dataclass(frozen=True, slots=True)
class Observation:
    content: str
    source_id: str
    modality: str = "text"
    observed_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))
    observation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    metadata: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def __post_init__(self) -> None:
        for name, value, limit in (("content", self.content, 100_000), ("source_id", self.source_id, 256),
                                   ("modality", self.modality, 64), ("observed_at", self.observed_at, 100),
                                   ("observation_id", self.observation_id, 256)):
            if not isinstance(value, str) or not value.strip() or len(value) > limit:
                raise ValueError(f"{name} must be bounded non-empty text")
        metadata = _freeze(self.metadata)
        if len(json.dumps(_json_value(metadata), allow_nan=False, ensure_ascii=False)) > 64_000:
            raise ValueError("observation metadata exceeds 64 KB")
        object.__setattr__(self, "metadata", metadata)


def _json_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_json_value(item) for item in value]
    return value
