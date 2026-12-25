from __future__ import annotations

import tomllib
from pathlib import Path

import optic_core
import optic_research_agent
import optic_research_common
import optic_research_monitor


def test_distribution_and_import_package_versions_are_synchronized():
    root = Path(__file__).resolve().parents[1]
    pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    versions = {
        pyproject["project"]["version"], optic_core.__version__,
        optic_research_agent.__version__, optic_research_common.__version__,
        optic_research_monitor.__version__,
    }
    assert versions == {"0.6.5"}


def test_current_provider_user_agents_are_synchronized():
    root = Path(__file__).resolve().parents[1]
    files = (
        "src/optic_core/adapters/openai_compatible.py", "src/optic_core/adapters/ollama.py",
        "src/optic_research_common/http.py", "src/optic_research_agent/arxiv.py",
        "src/optic_research_monitor/github.py", "src/optic_research_monitor/arxiv.py",
    )
    for relative in files:
        text = (root / relative).read_text(encoding="utf-8")
        assert "0.6.5" in text
        assert "0.6.2" not in text
