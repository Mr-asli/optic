"""Composition root for the implemented OPTIC cognitive baseline."""
from __future__ import annotations

from dataclasses import dataclass

from ..adapters.base import ModelAdapter
from ..adapters.ollama import OllamaAdapter
from ..adapters.openai_compatible import OpenAICompatibleAdapter
from ..config import Settings
from ..errors import ConfigurationError
from ..memory import Consolidator, DreamingEngine, JsonMemoryStore, SQLiteMemoryStore, WakeMemory, migrate_json_memory
from ..memory.consolidation import MemoryStore
from ..observability import configure_logging
from .orchestrator import Orchestrator


@dataclass(frozen=True, slots=True)
class RuntimeComponents:
    """Explicitly wired components; no background jobs or implicit memory promotion."""

    settings: Settings
    orchestrator: Orchestrator
    wake_memory: WakeMemory
    memory_store: MemoryStore
    consolidator: Consolidator
    dreaming: DreamingEngine


def create_runtime(adapter: ModelAdapter | None = None, settings: Settings | None = None) -> RuntimeComponents:
    """Build the runtime; provider calls are deferred, while the selected durable store is initialized."""
    resolved_settings = settings or Settings.from_env()
    configure_logging(resolved_settings)
    if adapter is None:
        if not resolved_settings.model_provider or not resolved_settings.model_name:
            raise ConfigurationError(
                "provide a ModelAdapter or configure OPTIC_MODEL_PROVIDER and OPTIC_MODEL_NAME"
            )
        if resolved_settings.model_provider == "ollama":
            adapter = OllamaAdapter(
                model=resolved_settings.model_name,
                base_url=resolved_settings.model_base_url or "http://127.0.0.1:11434",
                api_key=resolved_settings.model_api_key,
                timeout=resolved_settings.model_timeout_seconds,
            )
        else:
            adapter = OpenAICompatibleAdapter(
                base_url=resolved_settings.model_base_url or "",
                model=resolved_settings.model_name,
                api_key=resolved_settings.model_api_key,
                timeout=resolved_settings.model_timeout_seconds,
            )
    wake = WakeMemory(
        max_items=resolved_settings.max_wake_items,
        max_chars=resolved_settings.max_context_chars,
    )
    resolved_settings.data_dir.mkdir(parents=True, exist_ok=True)
    if resolved_settings.memory_backend == "sqlite":
        store = SQLiteMemoryStore(resolved_settings.data_dir / "memory.sqlite3")
        migrate_json_memory(resolved_settings.data_dir / "memory.json", store)
    else:
        store = JsonMemoryStore(resolved_settings.data_dir / "memory.json")
    consolidator = Consolidator(store)
    dreaming = DreamingEngine()
    orchestrator = Orchestrator(
        adapter,
        max_context_chars=resolved_settings.max_context_chars,
        wake_memory=wake,
    )
    return RuntimeComponents(
        settings=resolved_settings,
        orchestrator=orchestrator,
        wake_memory=wake,
        memory_store=store,
        consolidator=consolidator,
        dreaming=dreaming,
    )
