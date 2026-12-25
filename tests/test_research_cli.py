from __future__ import annotations

import json

import pytest

from optic_research_monitor.models import ResearchItem
from optic_research_monitor.storage import save_snapshot


def _item():
    return ResearchItem(id="W1", title="Paper", summary="Summary", authors=["A"],
                        published="2026-01-01", updated="2026-01-02", url="https://example.org/paper",
                        categories=["AI"], primary_category="AI", relevance_score=80,
                        relevance_reasons=["memory"])


def test_monitor_cli_validate_dashboard_and_publish_commands(tmp_path, monkeypatch, capsys):
    from optic_research_monitor import cli
    snapshot = save_snapshot([_item()], tmp_path / "research.json", query="memory")
    assert cli.main(["validate", str(snapshot)]) == 0
    assert "Valid snapshot" in capsys.readouterr().out
    output = tmp_path / "dashboard.html"
    assert cli.main(["dashboard", str(snapshot), "--output", str(output)]) == 0
    assert output.exists()
    monkeypatch.setattr(cli, "publish_snapshot", lambda *a, **k: {"created": 2, "skipped_duplicates": 1})
    assert cli.main(["publish", str(snapshot), "--repository", "owner/repo"]) == 0
    assert "Published 2" in capsys.readouterr().out


def test_monitor_cli_fetch_without_tracking_and_source_selection(tmp_path, monkeypatch, capsys):
    from optic_research_monitor import cli
    class Source:
        name = "fake"
        def fetch(self, query, max_results, *, timeout, pause): return [_item()]
    for name in ("arxiv", "crossref", "openalex", "semantic-scholar"):
        monkeypatch.setattr(cli, "ArxivSource", lambda: Source())
        monkeypatch.setattr(cli, "CrossrefSource", lambda: Source())
        monkeypatch.setattr(cli, "OpenAlexSource", lambda **kw: Source())
        monkeypatch.setattr(cli, "SemanticScholarSource", lambda **kw: Source())
        code = cli.main(["fetch", "--source", name, "--query", "memory", "--disable-tracking",
                         "--output-dir", str(tmp_path / name)])
        assert code == 0
        assert (tmp_path / name / "research.json").exists()
        assert (tmp_path / name / "index.html").exists()
        capsys.readouterr()


def test_monitor_cli_fetch_tracks_changes_and_reports_errors(tmp_path, monkeypatch, capsys):
    from optic_research_monitor import cli
    class Source:
        name = "fake"
        def fetch(self, query, max_results, *, timeout, pause): return [_item()]
    monkeypatch.setattr(cli, "ArxivSource", Source)
    output = tmp_path / "tracked"
    assert cli.main(["fetch", "--output-dir", str(output)]) == 0
    assert (output / "changes.json").exists()
    capsys.readouterr()
    with pytest.raises(SystemExit) as exc:
        cli.main(["fetch", "--source", "bad", "--output-dir", str(tmp_path / "bad")])
    assert exc.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


def test_monitor_cli_config_defaults_and_validation(tmp_path):
    from optic_research_monitor.cli import _load_config
    path = tmp_path / "invalid.toml"
    for content in ("not toml = [", "[research]\nmax_results=0", "[research]\nrequest_timeout_seconds=0",
                    "[research]\nkeywords='not-array'", "[research]\nminimum_issue_score=true",
                    "[research]\nmaximum_issues_per_run=21", "[research]\nquery=' '"):
        path.write_text(content, encoding="utf-8")
        with pytest.raises(ValueError):
            _load_config(path)


def test_agent_cli_profile_sources_and_atomic_output(tmp_path, monkeypatch):
    from optic_research_agent import cli
    profile_path = tmp_path / "profile.json"
    profile_path.write_text(json.dumps({"project_id": "optic", "mission": "mission", "research_areas": ["memory"]}), encoding="utf-8")
    assert cli._profile(profile_path).project_id == "optic"
    profile_path.write_text(json.dumps({"project_id": "optic", "mission": "mission", "research_areas": [], "extra": 1}), encoding="utf-8")
    with pytest.raises(ValueError):
        cli._profile(profile_path)
    for source in ("arxiv", "crossref", "openalex", "semantic-scholar"):
        assert cli._make_source(source, 1.0) is not None
    for timeout in (True, 0, 181, float("inf")):
        with pytest.raises(ValueError):
            cli._make_source("arxiv", timeout)
    with pytest.raises(ValueError):
        cli._make_source("bad", 1)
    target = tmp_path / "out" / "result.json"
    cli._write_json_atomic(target, '{"ok": true}')
    assert json.loads(target.read_text()) == {"ok": True}


def test_agent_cli_run_cycle_review_and_list(tmp_path, monkeypatch, capsys):
    from optic_research_agent import cli
    profile = tmp_path / "profile.json"
    profile.write_text(json.dumps({"project_id": "optic", "mission": "mission", "research_areas": ["memory"]}), encoding="utf-8")
    class Store:
        def __init__(self, path): pass
        def set_status(self, *a, **k): self.review = (a, k)
        def list_assessments(self, **kw): return [{"status": "candidate"}]
    class Agent:
        def __init__(self, *a, **k): pass
        def run(self, query): return []
        def plan_queries(self, max_queries): return ["memory"]
        def run_cycle(self, max_queries): return []
    monkeypatch.setattr(cli, "ResearchStore", Store)
    monkeypatch.setattr(cli, "ResearchAgent", Agent)
    db = tmp_path / "agent.sqlite3"
    assert cli.main(["run", "--profile", str(profile), "--database", str(db), "--query", "memory"]) == 0
    assert json.loads(capsys.readouterr().out) == []
    output = tmp_path / "cycle.json"
    assert cli.main(["cycle", "--profile", str(profile), "--database", str(db), "--output", str(output)]) == 0
    assert json.loads(output.read_text())["result_count"] == 0
    assert cli.main(["review", "--database", str(db), "--item-id", "x", "--status", "accepted"]) == 0
    capsys.readouterr()
    assert cli.main(["list", "--database", str(db)]) == 0
    assert json.loads(capsys.readouterr().out) == [{"status": "candidate"}]


def test_agent_cli_profile_rejects_non_object_and_missing_files(tmp_path):
    from optic_research_agent.cli import _profile
    path = tmp_path / "profile.json"
    path.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON object"):
        _profile(path)
    with pytest.raises(ValueError, match="could not load"):
        _profile(tmp_path / "missing.json")


def test_agent_cli_atomic_writer_cleans_temp_file_after_replace_failure(tmp_path, monkeypatch):
    import optic_research_agent.cli as cli
    target = tmp_path / "nested" / "result.json"
    monkeypatch.setattr(cli.os, "replace", lambda *args: (_ for _ in ()).throw(OSError("replace failure")))
    with pytest.raises(OSError, match="replace failure"):
        cli._write_json_atomic(target, "{}")
    assert not list(target.parent.glob("*.tmp"))


def test_agent_cli_reports_run_and_cycle_validation_errors(tmp_path, monkeypatch, capsys):
    from optic_research_agent import cli
    profile = tmp_path / "profile.json"
    profile.write_text(json.dumps({"project_id": "optic", "mission": "mission", "research_areas": ["memory"]}), encoding="utf-8")
    class Store:
        def __init__(self, path): pass
    monkeypatch.setattr(cli, "ResearchStore", Store)
    db = tmp_path / "validation.sqlite3"
    assert cli.main(["run", "--profile", str(profile), "--database", str(db), "--query", "memory", "--limit", "0"]) == 2
    assert "--limit" in capsys.readouterr().err
    assert cli.main(["cycle", "--profile", str(profile), "--database", str(db), "--limit", "0"]) == 2
    assert "--limit" in capsys.readouterr().err
    assert cli.main(["cycle", "--profile", str(profile), "--database", str(db), "--max-queries", "0"]) == 2
    assert "--max-queries" in capsys.readouterr().err
