"""Allowlisted deterministic operators; no dynamic code evaluation."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping
import math


@dataclass(frozen=True, slots=True)
class OperatorSpec:
    name: str
    handler: Callable[[Mapping[str, Any]], Any]
    required_fields: tuple[str, ...]
    max_input_bytes: int = 16_384

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.isidentifier():
            raise ValueError("operator name must be an identifier")
        if not callable(self.handler):
            raise ValueError("operator handler must be callable")
        if not isinstance(self.required_fields, (tuple, list)) or any(not isinstance(x, str) for x in self.required_fields):
            raise ValueError("required_fields must be a sequence of strings")
        object.__setattr__(self, "required_fields", tuple(self.required_fields))
        if isinstance(self.max_input_bytes, bool) or not isinstance(self.max_input_bytes, int) or not 1 <= self.max_input_bytes <= 1_000_000:
            raise ValueError("max_input_bytes must be between 1 and 1000000")


class OperatorRegistry:
    def __init__(self) -> None:
        self._operators: dict[str, OperatorSpec] = {}

    def register(self, spec: OperatorSpec) -> None:
        if not isinstance(spec, OperatorSpec):
            raise TypeError("spec must be an OperatorSpec")
        if spec.name in self._operators:
            raise ValueError(f"operator already registered: {spec.name}")
        self._operators[spec.name] = spec

    def execute(self, name: str, payload: Mapping[str, Any]) -> Any:
        if name not in self._operators:
            raise KeyError(f"operator is not allowlisted: {name}")
        if not isinstance(payload, Mapping):
            raise TypeError("operator payload must be a mapping")
        import json
        try:
            encoded = json.dumps(payload, allow_nan=False, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        except (TypeError, ValueError, RecursionError) as exc:
            raise ValueError("operator payload must be finite JSON data") from exc
        spec = self._operators[name]
        if len(encoded) > spec.max_input_bytes:
            raise ValueError("operator payload exceeds the configured byte limit")
        missing = set(spec.required_fields) - payload.keys()
        if missing:
            raise ValueError(f"operator payload is missing required fields: {sorted(missing)}")
        result = spec.handler(payload)
        output = json.dumps(result, allow_nan=False, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if len(output) > 1_000_000:
            raise ValueError("operator output exceeds the 1 MB safety limit")
        return result


def default_numeric_operators() -> OperatorRegistry:
    registry = OperatorRegistry()
    def binary(name: str, operation: Callable[[float, float], float]) -> None:
        def handler(data: Mapping[str, Any]) -> float:
            values = [data[key] for key in ("left", "right")]
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in values):
                raise ValueError("numeric operator inputs must be finite numbers")
            result = float(operation(float(values[0]), float(values[1])))
            if not math.isfinite(result):
                raise ValueError("numeric operator produced a non-finite result")
            return result
        registry.register(OperatorSpec(name, handler, ("left", "right")))
    binary("add", lambda a, b: a + b)
    binary("subtract", lambda a, b: a - b)
    binary("multiply", lambda a, b: a * b)
    binary("divide", lambda a, b: a / b if b != 0 else (_raise_zero()))
    return registry


def _raise_zero() -> float:
    raise ZeroDivisionError("division by zero")
