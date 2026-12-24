"""OPTIC model-agnostic cognitive engineering foundations."""
from .agent import AgentResult, AgentStep, BoundedAgent
from .contracts import (
    DreamProposal, MemoryRecord, ModelRequest, ModelResponse, TaskRequest, TaskResult, TaskStatus,
)
from .memory.retrieval import LexicalMemoryIndex, MemoryMatch
from .tools import ToolRegistry, ToolSpec

__all__ = [
    "AgentResult", "AgentStep", "BoundedAgent", "DreamProposal", "MemoryRecord",
    "ModelRequest", "ModelResponse", "TaskRequest", "TaskResult", "TaskStatus",
    "LexicalMemoryIndex", "MemoryMatch", "ToolRegistry", "ToolSpec",
]

__version__ = "0.5.2"
