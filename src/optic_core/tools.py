"""Explicit allow-list tool registry for bounded agent experiments."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Callable, Any


@dataclass(frozen=True, slots=True)
class ToolSpec:
    name: str
    description: str
    handler: Callable[[dict[str, Any]], str]
    requires_approval: bool = True


class ToolRegistry:
    def __init__(self, *, max_tools: int = 64, max_output_chars: int = 20_000,
                 max_argument_chars: int = 20_000) -> None:
        for name, value, upper in (("max_tools", max_tools, 256), ("max_output_chars", max_output_chars, 200_000),
                                   ("max_argument_chars", max_argument_chars, 200_000)):
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= upper:
                raise ValueError(f"{name} is outside its valid range")
        self.max_tools, self.max_output_chars = max_tools, max_output_chars
        self.max_argument_chars = max_argument_chars
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if not isinstance(spec, ToolSpec) or not isinstance(spec.name, str):
            raise ValueError("tool must have a valid ToolSpec name")
        if not spec.name or not spec.name.isascii() or not spec.name.replace("_", "").isalnum():
            raise ValueError("tool must have a valid ToolSpec name")
        if spec.name in self._tools:
            raise ValueError(f"tool already registered: {spec.name}")
        if len(self._tools) >= self.max_tools:
            raise ValueError("tool registry is full")
        if not isinstance(spec.description, str) or not spec.description.strip() or len(spec.description) > 2_000 or not callable(spec.handler):
            raise ValueError("tool description and handler are required and bounded")
        if not isinstance(spec.requires_approval, bool):
            raise ValueError("requires_approval must be boolean")
        self._tools[spec.name] = spec

    def is_registered(self, name: str) -> bool:
        return isinstance(name, str) and name in self._tools

    def describe(self) -> tuple[tuple[str, str, bool], ...]:
        return tuple((x.name, x.description, x.requires_approval) for x in self._tools.values())

    def requires_approval(self, name: str) -> bool:
        spec = self._tools.get(name)
        if spec is None:
            raise ValueError("tool is not registered")
        return spec.requires_approval

    def execute(self, name: str, arguments: dict[str, Any], *, approved: bool = False) -> str:
        spec = self._tools.get(name)
        if spec is None:
            raise ValueError("tool is not registered")
        if not isinstance(arguments, dict):
            raise ValueError("tool arguments must be an object")
        if not isinstance(approved, bool):
            raise ValueError("approved must be boolean")
        try:
            encoded = json.dumps(arguments, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        except (TypeError, ValueError, RecursionError) as exc:
            raise ValueError("tool arguments must be finite JSON data") from exc
        if len(encoded) > self.max_argument_chars:
            raise ValueError("tool arguments exceed the configured size limit")
        if spec.requires_approval and not approved:
            raise PermissionError("tool execution requires explicit approval")
        result = spec.handler(arguments)
        if not isinstance(result, str):
            raise TypeError("tool handler must return text")
        return result[:self.max_output_chars]
