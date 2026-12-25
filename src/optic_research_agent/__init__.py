"""Independent OPTIC research and development agent package."""
from .arxiv import ArxivSource
from .engine import ResearchAgent
from .models import Assessment, ProjectProfile, ResearchAnalyst, ResearchItem, ResearchSource
from .store import ResearchStore

__all__ = ["ArxivSource", "ResearchAgent", "Assessment", "ProjectProfile", "ResearchAnalyst", "ResearchItem", "ResearchSource", "ResearchStore"]

__version__ = "0.6.5"
