"""Validated environment configuration; secrets are optional and never logged."""

from __future__ import annotations

import os
import math
from dataclasses import dataclass, field
from pathlib import Path

from .errors import ConfigurationError


def _bounded_float(name: str, raw: str | None, default: float, low: float, high: float) -> float:
    if raw is None or raw == "":
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be a number") from exc
    if not math.isfinite(value) or not low <= value <= high:
        raise ConfigurationError(f"{name} must be between {low} and {high}")
    return value


def _bounded_int(name: str, raw: str | None, default: int, low: int, high: int) -> int:
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be an integer") from exc
    if not low <= value <= high:
        raise ConfigurationError(f"{name} must be between {low} and {high}")
    return value


@dataclass(frozen=True, slots=True)
class Settings:
    environment: str = "development"
    log_level: str = "INFO"
    data_dir: Path = Path(".optic-data")
    max_wake_items: int = 64
    max_context_chars: int = 24_000
    model_provider: str | None = None
    model_name: str | None = None
    model_base_url: str | None = None
    model_timeout_seconds: float = 120.0
    model_api_key: str | None = field(default=None, repr=False, compare=False)
    memory_backend: str = "sqlite"

    @classmethod
    def from_env(cls, environ: dict[str, str] | None = None) -> "Settings":
        env = os.environ if environ is None else environ
        level = env.get("OPTIC_LOG_LEVEL", "INFO").upper()
        if level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ConfigurationError("OPTIC_LOG_LEVEL is not a supported logging level")
        environment = env.get("OPTIC_ENV", "development").strip().lower()
        if environment not in {"development", "test", "production"}:
            raise ConfigurationError("OPTIC_ENV must be development, test, or production")
        raw_data_dir = env.get("OPTIC_DATA_DIR", ".optic-data")
        if not raw_data_dir.strip():
            raise ConfigurationError("OPTIC_DATA_DIR must not be empty")
        data_dir = Path(raw_data_dir).expanduser()
        if not str(data_dir).strip():
            raise ConfigurationError("OPTIC_DATA_DIR must not be empty")
        provider = env.get("OPTIC_MODEL_PROVIDER", "").strip().lower() or None
        if provider not in {None, "ollama", "openai-compatible"}:
            raise ConfigurationError("OPTIC_MODEL_PROVIDER must be ollama or openai-compatible")
        model_name = env.get("OPTIC_MODEL_NAME", "").strip() or None
        default_base = "http://127.0.0.1:11434" if provider == "ollama" else None
        model_base_url = env.get("OPTIC_MODEL_BASE_URL", default_base or "").strip() or None
        if provider and not model_name:
            raise ConfigurationError("OPTIC_MODEL_NAME is required when a model provider is configured")
        if provider == "openai-compatible" and not model_base_url:
            raise ConfigurationError("OPTIC_MODEL_BASE_URL is required for openai-compatible providers")
        memory_backend = env.get("OPTIC_MEMORY_BACKEND", "sqlite").strip().lower()
        if memory_backend not in {"sqlite", "json"}:
            raise ConfigurationError("OPTIC_MEMORY_BACKEND must be sqlite or json")
        api_key = env.get("OPTIC_OLLAMA_API_KEY", "") if provider == "ollama" else env.get("OPTIC_MODEL_API_KEY", "")
        return cls(
            environment=environment, log_level=level, data_dir=data_dir,
            max_wake_items=_bounded_int("OPTIC_MAX_WAKE_ITEMS", env.get("OPTIC_MAX_WAKE_ITEMS"), 64, 1, 10_000),
            max_context_chars=_bounded_int("OPTIC_MAX_CONTEXT_CHARS", env.get("OPTIC_MAX_CONTEXT_CHARS"), 24_000, 256, 2_000_000),
            model_provider=provider,
            model_name=model_name,
            model_base_url=model_base_url,
            model_timeout_seconds=_bounded_float("OPTIC_MODEL_TIMEOUT_SECONDS", env.get("OPTIC_MODEL_TIMEOUT_SECONDS"), 120.0, 0.1, 600.0),
            model_api_key=api_key.strip() or None,
            memory_backend=memory_backend,
        )
