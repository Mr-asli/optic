from pathlib import Path

from optic_research_monitor.cli import _load_config
from optic_research_monitor.sources.arxiv import ArxivSource


def test_research_config_loads_expected_defaults():
    config = _load_config(Path("config/research.toml"))
    assert config["max_results"] == 100
    assert "memory consolidation" in config["keywords"]


def test_arxiv_source_exposes_source_identity():
    assert ArxivSource.name == "arXiv"


def test_explicit_missing_config_fails_closed(tmp_path):
    import pytest
    with pytest.raises(FileNotFoundError):
        _load_config(tmp_path / "missing.toml")

def test_invalid_config_values_are_rejected(tmp_path):
    import pytest
    path = tmp_path / "bad.toml"
    path.write_text("[research]\nsource = 'unknown'\n", encoding="utf-8")
    with pytest.raises(ValueError):
        _load_config(path)
