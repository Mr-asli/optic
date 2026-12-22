"""Composition root for the implemented OPTIC cognitive baseline."""
from __future__ import annotations

from dataclasses import dataclass

from ..adapters.base import ModelAdapter
from ..config import Settings
from ..memory import Consolidator, DreamingEngine, JsonMemoryStore, WakeMemory
from ..observability import configure_logging
from .orchestrator import Orchestrator


@dataclass(frozen=True, slots=True)
class RuntimeComponents:
    """Explicitly wired components; no background jobs or implicit memory promotion."""

    settings: Settings
    orchestrator: Orchestrator
    wake_memory: WakeMemory
    memory_store: JsonMemoryStore
    consolidator: Consolidator
    dreaming: DreamingEngine


def create_runtime(adapter: ModelAdapter, settings: Settings | None = None) -> RuntimeComponents:
    """Build the baseline runtime without making network calls or writing files."""
    resolved_settings = settings or Settings.from_env()
    configure_logging(resolved_settings)
    wake = WakeMemory(
        max_items=resolved_settings.max_wake_items,
        max_chars=resolved_settings.max_context_chars,
    )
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
