"""Validated environment configuration; secrets are optional and never logged."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from .errors import ConfigurationError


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
    model_api_key: str | None = field(default=None, repr=False, compare=False)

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
        return cls(
            environment=environment, log_level=level, data_dir=data_dir,
            max_wake_items=_bounded_int("OPTIC_MAX_WAKE_ITEMS", env.get("OPTIC_MAX_WAKE_ITEMS"), 64, 1, 10_000),
            max_context_chars=_bounded_int("OPTIC_MAX_CONTEXT_CHARS", env.get("OPTIC_MAX_CONTEXT_CHARS"), 24_000, 256, 2_000_000),
            model_provider=(env.get("OPTIC_MODEL_PROVIDER", "").strip() or None),
            model_name=(env.get("OPTIC_MODEL_NAME", "").strip() or None),
            model_api_key=(env.get("OPTIC_MODEL_API_KEY", "").strip() or None),
        )
