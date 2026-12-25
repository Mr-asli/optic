from __future__ import annotations

from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import pytest

from optic_core.agent import BoundedAgent
from optic_core.contracts import MemoryRecord, ModelResponse
from optic_core.errors import PersistenceError
from optic_core.memory import Consolidator, HybridMemoryRetriever, SQLiteMemoryStore
from optic_core.tools import ToolRegistry, ToolSpec
from optic_research_agent import ProjectProfile, ResearchAgent, ResearchItem, ResearchStore
from optic_research_agent.arxiv import ArxivSource


@pytest.fixture(autouse=True)
def reset_arxiv_process_rate_limiter(monkeypatch):
    monkeypatch.setattr(ArxivSource, "_last_request_finished", None)


def rec(rid: str, content: str, source: str = "test") -> MemoryRecord:
    return MemoryRecord(rid, content, source)


def test_sqlite_memory_round_trip_and_integrity(tmp_path: Path):
    store = SQLiteMemoryStore(tmp_path / "memory.sqlite3")
    store.save([rec("one", "durable memory")])
    assert store.load() == [rec("one", "durable memory")]
    assert store.integrity_check()


def test_sqlite_merge_is_idempotent_and_preserves_provenance(tmp_path: Path):
    store = SQLiteMemoryStore(tmp_path / "memory.sqlite3")
    consolidator = Consolidator(store)
    alias = rec("b", "same content", "paper")
    consolidator.consolidate([rec("a", "same content"), alias])
    consolidator.consolidate([alias])
    result = store.load()
    assert len(result) == 1
    assert result[0].metadata["duplicate_provenance"][0]["record_id"] == "b"


def test_sqlite_merge_rolls_back_on_id_conflict(tmp_path: Path):
    store = SQLiteMemoryStore(tmp_path / "memory.sqlite3")
    original = rec("same", "original")
    store.save([original])
    with pytest.raises(PersistenceError):
        Consolidator(store).consolidate([rec("same", "changed")])
    assert store.load() == [original]


def test_sqlite_rejects_unbounded_batch_without_consuming_all(tmp_path: Path):
    store = SQLiteMemoryStore(tmp_path / "bounded.sqlite3")
    def endless():
        index = 0
        while True:
            yield rec(str(index), "x")
            index += 1
    with pytest.raises(PersistenceError):
        store.merge(endless(), max_incoming_records=2)


def test_hybrid_retriever_uses_injected_embedder_and_exposes_scores():
    records = [rec("a", "alpha topic"), rec("b", "beta topic")]
    class Embedder:
        def embed(self, texts):
            return [[1.0, 0.0], [1.0, 0.0], [0.0, 1.0]]
    matches = HybridMemoryRetriever(records, Embedder()).search("unmatched query", limit=2)
    assert matches[0].record.record_id == "a"
    assert matches[0].semantic_score == 1.0


def test_hybrid_retriever_rejects_dimension_mismatch():
    class BadEmbedder:
        def embed(self, texts): return [[1.0], [1.0, 2.0]]
    with pytest.raises(ValueError):
        HybridMemoryRetriever([rec("a", "x")], BadEmbedder()).search("query")


def test_tool_registry_bounds_json_arguments():
    registry = ToolRegistry(max_argument_chars=10)
    registry.register(ToolSpec("lookup", "lookup", lambda args: "ok"))
    with pytest.raises(ValueError):
        registry.execute("lookup", {"large": "value"}, approved=True)


def test_agent_normalizes_adapter_failure_and_does_not_execute_tools():
    calls = []
    registry = ToolRegistry()
    registry.register(ToolSpec("danger", "must not run", lambda args: calls.append(1) or "x"))
    class Broken:
        def complete(self, request): raise RuntimeError("secret endpoint")
    result = BoundedAgent(Broken(), registry).run("task", approved_tools=frozenset({"danger"}))
    assert result.status == "failed"
    assert calls == []
    assert "secret endpoint" not in result.answer


class FakeSource:
    name = "fake"
    def __init__(self, items): self.items = items
    def search(self, query, *, limit=20): return self.items[:limit]


def profile():
    return ProjectProfile("optic", "Build general cognitive systems", ("memory systems", "reasoning", "agent planning"),
                          open_questions=("reliable long horizon planning",))


def test_research_agent_is_standalone_deduplicates_and_persists(tmp_path: Path):
    item1 = ResearchItem("paper-1", "Memory systems for reasoning", "A study of memory systems and reasoning.",
                         "https://EXAMPLE.org/paper/1/", "fake")
    item2 = ResearchItem("paper-1", "Memory systems for reasoning", "A study of memory systems and reasoning.",
                         "https://example.org/paper/1", "fake")
    store = ResearchStore(tmp_path / "research.sqlite3")
    agent = ResearchAgent(profile(), [FakeSource([item1]), FakeSource([item2])], store)
    results = agent.run("memory reasoning")
    assert len(results) == 1
    assert results[0].status == "candidate"
    assert results[0].item.url == "https://EXAMPLE.org/paper/1/"
    assert store.list_assessments()[0]["item"]["url"] == "https://EXAMPLE.org/paper/1/"


def test_research_human_decision_is_not_overwritten(tmp_path: Path):
    item = ResearchItem("p1", "Agent planning", "Agent planning research", "https://example.org/p1", "fake")
    store = ResearchStore(tmp_path / "research.sqlite3")
    agent = ResearchAgent(profile(), [FakeSource([item])], store)
    agent.run("agent planning")
    store.set_status("p1", "accepted")
    agent.run("agent planning")
    assert store.list_assessments()[0]["status"] == "accepted"


def test_research_agent_rejects_non_http_url(tmp_path: Path):
    item = ResearchItem("p1", "title", "abstract", "file:///tmp/a", "fake")
    agent = ResearchAgent(profile(), [FakeSource([item])], ResearchStore(tmp_path / "r.sqlite3"))
    with pytest.raises(ValueError):
        agent.run("query")


def test_arxiv_source_parses_bounded_atom_feed():
    payload = b'''<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">
      <entry><id>https://arxiv.org/abs/2301.5678v1</id><title>Research title</title>
      <summary>Research abstract</summary><published>2026-01-01</published>
      <author><name>A. Researcher</name></author></entry></feed>'''
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, limit): return payload
    with patch("optic_research_agent.arxiv._open_no_redirect", return_value=Response()):
        result = ArxivSource().search("all:memory", limit=1)
    assert result[0].item_id == "2301.5678v1"
    assert result[0].authors == ("A. Researcher",)



def test_arxiv_source_normalizes_natural_language_and_preserves_advanced_query():
    import urllib.parse

    captured = {}
    payload = b'<feed xmlns="http://www.w3.org/2005/Atom" />'

    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, limit): return payload

    def fake_urlopen(request, timeout):
        captured["query"] = urllib.parse.parse_qs(urllib.parse.urlparse(request.full_url).query)["search_query"][0]
        return Response()

    with patch("optic_research_agent.arxiv._open_no_redirect", side_effect=fake_urlopen):
        ArxivSource().search("neural memory consolidation", limit=1)
    assert captured["query"] == 'all:"neural memory consolidation"'

    with patch("optic_research_agent.arxiv._open_no_redirect", side_effect=fake_urlopen):
        ArxivSource().search('ti:"neural memory" AND cat:q-bio.NC', limit=1)
    assert captured["query"] == 'ti:"neural memory" AND cat:q-bio.NC'



def test_arxiv_source_enforces_process_wide_request_interval(monkeypatch):
    import optic_research_agent.arxiv as arxiv_module

    clock = [100.0]
    request_times = []
    payload = b'<feed xmlns="http://www.w3.org/2005/Atom" />'

    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, limit): return payload

    def fake_sleep(seconds):
        assert seconds > 0
        clock[0] += seconds

    def fake_urlopen(request, timeout):
        request_times.append(clock[0])
        clock[0] += 0.25
        return Response()

    monkeypatch.setattr(arxiv_module, "monotonic", lambda: clock[0])
    monkeypatch.setattr(arxiv_module, "sleep", fake_sleep)
    monkeypatch.setattr(arxiv_module, "_open_no_redirect", fake_urlopen)
    monkeypatch.setattr(ArxivSource, "_last_request_finished", None)

    ArxivSource().search("first query", limit=1)
    ArxivSource().search("second query", limit=1)

    assert len(request_times) == 2
    assert request_times[1] - request_times[0] >= 3.0


def test_arxiv_source_serializes_concurrent_adapter_instances(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier, Lock
    from time import sleep as real_sleep
    import optic_research_agent.arxiv as arxiv_module

    payload = b'<feed xmlns="http://www.w3.org/2005/Atom" />'
    active = 0
    maximum_active = 0
    guard = Lock()

    class Response:
        def __enter__(self): return self
        def __exit__(self, *args):
            nonlocal active
            with guard:
                active -= 1
        def read(self, limit):
            real_sleep(0.05)
            return payload

    def fake_urlopen(request, timeout):
        nonlocal active, maximum_active
        with guard:
            active += 1
            maximum_active = max(maximum_active, active)
        return Response()

    barrier = Barrier(2)
    monkeypatch.setattr(arxiv_module, "_open_no_redirect", fake_urlopen)
    # This test isolates serialization; the separate interval test verifies pacing.
    monkeypatch.setattr(arxiv_module, "sleep", lambda seconds: None)

    def search(query):
        barrier.wait(timeout=2)
        return ArxivSource().search(query, limit=1)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(search, ("first", "second")))

    assert maximum_active == 1

def test_arxiv_source_rejects_non_utf8_response():
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, limit): return b"\xff\xfe\xfa"

    with patch("optic_research_agent.arxiv._open_no_redirect", return_value=Response()):
        with pytest.raises(ValueError, match="non-UTF-8"):
            ArxivSource().search("query")

def test_arxiv_source_rejects_dtd():
    payload = b'<!DOCTYPE feed [<!ENTITY x "bad">]><feed xmlns="http://www.w3.org/2005/Atom" />'
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, limit): return payload
    with patch("optic_research_agent.arxiv._open_no_redirect", return_value=Response()):
        with pytest.raises(ValueError):
            ArxivSource().search("query")


def test_sqlite_concurrent_consolidators_do_not_lose_records(tmp_path: Path):
    from concurrent.futures import ThreadPoolExecutor

    path = tmp_path / "concurrent.sqlite3"
    stores = [SQLiteMemoryStore(path), SQLiteMemoryStore(path)]
    def add(index):
        return Consolidator(stores[index]).consolidate([rec(f"r{index}", f"content {index}")])
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(add, (0, 1)))
    assert {item.record_id for item in SQLiteMemoryStore(path).load()} == {"r0", "r1"}



def test_research_agent_run_cli_preserves_legacy_flat_json_output(tmp_path, monkeypatch, capsys):
    import json
    from optic_research_agent import cli

    profile_path = tmp_path / "profile.json"
    profile_path.write_text(json.dumps({
        "project_id": "optic", "mission": "research",
        "research_areas": ["memory"], "current_capabilities": [],
        "open_questions": [], "constraints": [],
    }), encoding="utf-8")
    item = ResearchItem("legacy-cli-1", "Memory paper", "Memory abstract",
                        "https://example.org/memory", "fake")

    class StubSource:
        name = "fake"
        def search(self, query, *, limit=20):
            return [item]

    monkeypatch.setattr(cli, "_make_source", lambda name, timeout: StubSource())
    result = cli.main([
        "run", "--profile", str(profile_path), "--database", str(tmp_path / "agent.sqlite3"),
        "--query", "memory",
    ])
    assert result == 0
    output = json.loads(capsys.readouterr().out)
    assert len(output) == 1
    assert set(output[0]) == {"id", "title", "url", "relevance", "matched_topics", "impact", "status"}
    assert output[0]["id"] == "legacy-cli-1"

def test_research_agent_cycle_plans_from_open_questions_and_areas(tmp_path: Path):
    item = ResearchItem("p2", "Long horizon planning", "Reliable long horizon planning methods.",
                       "https://example.org/p2", "fake")
    source = FakeSource([item])
    agent = ResearchAgent(profile(), [source], ResearchStore(tmp_path / "cycle.sqlite3"))
    queries = agent.plan_queries()
    assert queries[0] == profile().open_questions[0]
    results = agent.run_cycle(max_queries=3)
    assert results and results[0].item.item_id == "p2"


def test_research_agent_rejects_same_id_with_conflicting_urls(tmp_path: Path):
    first = ResearchItem("shared", "First", "abstract", "https://example.org/a", "fake")
    second = ResearchItem("shared", "Second", "abstract", "https://example.org/b", "fake")
    agent = ResearchAgent(profile(), [FakeSource([first, second])], ResearchStore(tmp_path / "conflict.sqlite3"))
    with pytest.raises(ValueError):
        agent.run("query")


def test_research_store_preserves_deferred_review_status(tmp_path: Path):
    item = ResearchItem("p3", "Agent planning", "Agent planning research", "https://example.org/p3", "fake")
    store = ResearchStore(tmp_path / "deferred.sqlite3")
    agent = ResearchAgent(profile(), [FakeSource([item])], store)
    agent.run("agent planning")
    store.set_status("p3", "deferred")
    agent.run("agent planning")
    assert store.list_assessments()[0]["status"] == "deferred"


def test_agent_journal_records_only_bounded_audit_events(tmp_path: Path):
    from optic_core.runtime import SQLiteAgentJournal
    class FinishAdapter:
        def complete(self, request):
            return ModelResponse('{"action":"finish","answer":"complete"}', "test", "mock")
    journal = SQLiteAgentJournal(tmp_path / "agent.sqlite3")
    result = BoundedAgent(FinishAdapter(), ToolRegistry(), journal=journal).run("goal", run_id="run-1")
    assert result.status == "completed"
    events = journal.list_events("run-1")
    assert [event["event_type"] for event in events] == ["run_started", "planner_step", "run_completed"]
    assert all("goal" not in event["detail"] for event in events)


def test_agent_journal_does_not_mark_unapproved_tool_as_started(tmp_path: Path):
    from optic_core.runtime import SQLiteAgentJournal
    calls = []
    registry = ToolRegistry()
    registry.register(ToolSpec("lookup", "lookup", lambda args: calls.append(1) or "done"))
    class ToolAdapter:
        def complete(self, request):
            return ModelResponse('{"action":"tool","name":"lookup","arguments":{}}', "test", "mock")
    journal = SQLiteAgentJournal(tmp_path / "approval.sqlite3")
    result = BoundedAgent(ToolAdapter(), registry, journal=journal).run("goal", run_id="approval-1")
    assert result.status == "approval_required"
    assert calls == []
    kinds = [event["event_type"] for event in journal.list_events("approval-1")]
    assert "approval_required" in kinds
    assert "tool_started" not in kinds


def test_agent_journal_failure_after_tool_never_suggests_blind_retry():
    calls = []
    class BrokenJournal:
        def append(self, run_id, sequence, event_type, detail):
            if event_type == "tool_completed":
                raise OSError("disk full")
    registry = ToolRegistry()
    registry.register(ToolSpec("lookup", "lookup", lambda args: calls.append(1) or "done", requires_approval=False))
    class SequenceAdapter:
        def __init__(self): self.index = 0
        def complete(self, request):
            self.index += 1
            action = '{"action":"tool","name":"lookup","arguments":{}}' if self.index == 1 else '{"action":"finish","answer":"done"}'
            return ModelResponse(action, "test", "mock")
    result = BoundedAgent(SequenceAdapter(), registry, journal=BrokenJournal()).run("goal", run_id="unknown-1")
    assert result.status == "outcome_unknown"
    assert calls == [1]
    assert "do not retry blindly" in result.answer


def test_agent_rejects_duplicate_json_action_keys():
    class DuplicateAdapter:
        def complete(self, request):
            return ModelResponse('{"action":"finish","action":"tool","name":"shell","arguments":{}}', "test", "mock")
    result = BoundedAgent(DuplicateAdapter(), ToolRegistry()).run("goal")
    assert result.status == "failed"
    assert "Planner execution failed" in result.answer


def test_runtime_imports_existing_json_memory_once_without_deleting_source(tmp_path):
    import hashlib
    from optic_core.config import Settings
    from optic_core.contracts import MemoryRecord
    from optic_core.memory.consolidation import JsonMemoryStore
    from optic_core.runtime import create_runtime
    from optic_core.adapters.mock import MockModelAdapter

    data_dir = tmp_path / "data"
    legacy = data_dir / "memory.json"
    record = MemoryRecord("legacy-1", "preserve this record", "legacy", metadata={"nested": {"ok": True}})
    JsonMemoryStore(legacy).save([record])
    original_hash = hashlib.sha256(legacy.read_bytes()).hexdigest()
    runtime = create_runtime(MockModelAdapter(), Settings(data_dir=data_dir))
    assert [r.record_id for r in runtime.memory_store.load()] == ["legacy-1"]
    assert hashlib.sha256(legacy.read_bytes()).hexdigest() == original_hash
    assert runtime.memory_store.load()[0].metadata["nested"]["ok"] is True
    runtime2 = create_runtime(MockModelAdapter(), Settings(data_dir=data_dir))
    assert [r.record_id for r in runtime2.memory_store.load()] == ["legacy-1"]


def test_research_item_metadata_is_recursively_immutable_and_detached():
    from optic_research_agent.models import ResearchItem

    original = {"categories": ["neuroscience"], "provider": {"record": "abc"}}
    item = ResearchItem(
        item_id="paper-1", title="A paper", abstract="Abstract", url="https://example.org/paper",
        source="OpenAlex", metadata=original,
    )
    original["categories"].append("tampered")
    original["provider"]["record"] = "changed"
    assert item.metadata["categories"] == ("neuroscience",)
    assert item.metadata["provider"]["record"] == "abc"
    with pytest.raises(TypeError):
        item.metadata["provider"]["record"] = "mutated"
    with pytest.raises(AttributeError):
        item.metadata["categories"].append("mutated")


def test_research_item_rejects_non_string_metadata_keys_and_invalid_publication_date():
    from optic_research_agent.models import ResearchItem

    with pytest.raises(ValueError, match="metadata"):
        ResearchItem(item_id="paper-2", title="A", abstract="", url="https://example.org",
                     source="Crossref", metadata={1: "not allowed"})
    with pytest.raises(ValueError, match="published_at"):
        ResearchItem(item_id="paper-3", title="A", abstract="", url="https://example.org",
                     source="Crossref", published_at=None)


def test_agent_source_preserves_shared_provider_metadata(monkeypatch):
    from optic_research_agent.sources import CrossrefResearchSource
    from optic_research_common.models import ResearchRecord

    class Provider:
        def search(self, query, *, limit=20):
            return [ResearchRecord(
                record_id="doi:10.1234/example", title="Paper", abstract="Abstract",
                authors=("Author",), published_at="2025-01-01", updated_at="2025-02-01",
                url="https://doi.org/10.1234/example", source="Crossref",
                categories=("biology",), doi="10.1234/example",
            )]

    source = CrossrefResearchSource()
    source.provider = Provider()
    item = source.search("biology")[0]
    assert item.metadata["categories"] == ("biology",)
    assert item.metadata["doi"] == "10.1234/example"
    assert item.metadata["updated_at"] == "2025-02-01"


def test_research_store_persists_recursively_immutable_metadata(tmp_path):
    from optic_research_agent.models import Assessment, ResearchItem
    from optic_research_agent.store import ResearchStore

    item = ResearchItem(
        item_id="paper-store-1", title="Paper", abstract="Abstract",
        url="https://example.org/paper-store-1", source="OpenAlex",
        metadata={"categories": ["biology"], "provider": {"doi": "10.1234/optic"}},
    )
    assessment = Assessment(
        item=item, relevance=0.8, matched_topics=("biology",), summary="Relevant.",
        potential_impact="Potential.",
    )
    store = ResearchStore(tmp_path / "research.sqlite3")
    store.upsert(assessment)
    saved = store.list_assessments()[0]["item"]["metadata"]
    assert saved == {"categories": ["biology"], "provider": {"doi": "10.1234/optic"}}


def test_research_agent_reviews_are_append_only_and_auditable(tmp_path: Path):
    item = ResearchItem("review-1", "Agent planning", "Agent planning methods", "https://example.org/review-1", "fake")
    store = ResearchStore(tmp_path / "reviews.sqlite3")
    ResearchAgent(profile(), [FakeSource([item])], store).run("agent planning")

    store.set_status("review-1", "accepted", reviewer="human-reviewer", rationale="Evidence was reviewed.")
    store.set_status("review-1", "deferred", reviewer="second-reviewer", rationale="Await independent replication.")

    history = store.list_review_history("review-1")
    assert [entry["to_status"] for entry in history] == ["deferred", "accepted"]
    assert history[0]["from_status"] == "accepted"
    assert history[0]["reviewer"] == "second-reviewer"
    assert history[0]["rationale"] == "Await independent replication."
    assert history[1]["reviewer"] == "human-reviewer"
    assert store.list_assessments()[0]["status"] == "deferred"


def test_research_agent_review_validation_and_idempotency(tmp_path: Path):
    item = ResearchItem("review-2", "Agent planning", "Agent planning methods", "https://example.org/review-2", "fake")
    store = ResearchStore(tmp_path / "reviews.sqlite3")
    ResearchAgent(profile(), [FakeSource([item])], store).run("agent planning")

    with pytest.raises(ValueError):
        store.set_status("review-2", ["accepted"])
    with pytest.raises(ValueError):
        store.set_status("review-2", "accepted", reviewer=" ")
    store.set_status("review-2", "accepted", reviewer="reviewer", rationale="Reviewed.")
    store.set_status("review-2", "accepted", reviewer="reviewer-2", rationale="Same status.")
    assert len(store.list_review_history("review-2")) == 1


def test_research_store_schema_v1_upgrade_preserves_existing_items(tmp_path: Path):
    import json
    import sqlite3
    from optic_research_agent.models import Assessment
    from optic_research_agent.store import ResearchStore

    path = tmp_path / "research-v1.sqlite3"
    item = ResearchItem("legacy-review", "Legacy", "Abstract", "https://example.org/legacy", "fake")
    assessment = Assessment(item, 0.3, (), "Summary", "Impact")
    payload = json.dumps({"item_id": item.item_id, "title": item.title, "abstract": item.abstract,
                         "url": item.url, "source": item.source, "published_at": item.published_at,
                         "authors": list(item.authors), "metadata": {}}, ensure_ascii=False)
    score = json.dumps({"relevance": assessment.relevance, "matched_topics": [], "summary": assessment.summary,
                        "potential_impact": assessment.potential_impact, "risks": [],
                        "suggested_experiments": [], "confidence": assessment.confidence,
                        "created_at": assessment.created_at}, ensure_ascii=False)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE research_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        db.execute("INSERT INTO research_meta VALUES('schema_version','1')")
        db.execute("""CREATE TABLE research_items (item_id TEXT PRIMARY KEY, payload TEXT NOT NULL,
                    assessment TEXT NOT NULL, status TEXT NOT NULL, updated_at TEXT NOT NULL)""")
        db.execute("INSERT INTO research_items VALUES(?,?,?,?,?)",
                   (item.item_id, payload, score, "accepted", assessment.created_at))

    store = ResearchStore(path)
    assert store.list_assessments()[0]["status"] == "accepted"
    assert store.list_review_history("legacy-review") == []
    with closing(sqlite3.connect(path)) as db, db:
        assert db.execute("SELECT value FROM research_meta WHERE key='schema_version'").fetchone()[0] == "2"


def test_monitor_research_item_enforces_bounded_external_fields():
    from optic_research_monitor.models import ResearchItem as MonitorResearchItem

    with pytest.raises(ValueError, match="summary"):
        MonitorResearchItem("id", "title", "x" * 100_001, [], "", "", "https://example.org")
    with pytest.raises(ValueError, match="authors"):
        MonitorResearchItem("id", "title", "summary", ["author"] * 101, "", "", "https://example.org")


def test_hybrid_retriever_validates_limit_even_without_embedder():
    retriever = HybridMemoryRetriever([rec("a", "memory retrieval")])
    for invalid in (0, -1, 101, True, 1.5):
        with pytest.raises(ValueError, match="limit"):
            retriever.search("memory", limit=invalid)


def test_hybrid_retriever_handles_large_finite_embeddings_without_overflow():
    records = [rec("a", "alpha"), rec("b", "beta")]
    class LargeEmbedder:
        def embed(self, texts):
            return [[1e308, 1e308], [1e308, 1e308], [1e308, -1e308]]
    results = HybridMemoryRetriever(records, LargeEmbedder()).search("unmatched", limit=2)
    assert results[0].record.record_id == "a"
    assert results[0].semantic_score == pytest.approx(1.0)
    assert results[1].semantic_score == pytest.approx(0.0)


def test_hybrid_retriever_rejects_empty_and_inconsistent_embedding_dimensions():
    class EmptyEmbedder:
        def embed(self, texts): return [[], [], []]
    with pytest.raises(ValueError, match="dimensions"):
        HybridMemoryRetriever([rec("a", "alpha"), rec("b", "beta")], EmptyEmbedder()).search("query")

    class InconsistentEmbedder:
        def embed(self, texts): return [[1.0, 0.0], [1.0], [0.0, 1.0]]
    with pytest.raises(ValueError, match="inconsistent"):
        HybridMemoryRetriever([rec("a", "alpha"), rec("b", "beta")], InconsistentEmbedder()).search("query")


def test_research_agent_run_cycle_plans_queries_and_deduplicates(tmp_path: Path):
    item = ResearchItem("cycle-1", "Memory and reasoning", "A study of memory and reasoning.",
                        "https://example.org/cycle-1", "fake")
    source = FakeSource([item])
    store = ResearchStore(tmp_path / "cycle.sqlite3")
    agent = ResearchAgent(profile(), [source], store)
    results = agent.run_cycle(max_queries=5)
    assert len(source.items) == 1
    assert len(results) == 1
    assert results[0].item.item_id == "cycle-1"
    assert store.list_assessments()[0]["item"]["item_id"] == "cycle-1"


def test_research_agent_cycle_cli_writes_atomic_machine_readable_output(tmp_path: Path, monkeypatch):
    import json
    from optic_research_agent import cli

    profile_path = tmp_path / "profile.json"
    profile_path.write_text(json.dumps({
        "project_id": "optic",
        "mission": "Explore general cognition",
        "research_areas": ["memory systems"],
        "open_questions": ["long horizon planning"],
    }), encoding="utf-8")
    output_path = tmp_path / "artifacts" / "cycle.json"
    source_item = ResearchItem("cycle-cli-1", "Planning research", "Planning abstract",
                               "https://example.org/planning", "fake")

    class StubSource:
        name = "fake"
        def search(self, query, *, limit=20):
            return [source_item]

    monkeypatch.setattr(cli, "_make_source", lambda name, timeout: StubSource())
    result = cli.main([
        "cycle", "--profile", str(profile_path), "--database", str(tmp_path / "agent.sqlite3"),
        "--max-queries", "2", "--output", str(output_path),
    ])
    assert result == 0
    payload = json.loads(output_path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 1
    assert payload["profile_id"] == "optic"
    assert len(payload["queries"]) == 2
    assert payload["result_count"] == 1
    assert payload["results"][0]["item"]["id"] == "cycle-cli-1"
    assert not list(output_path.parent.glob("*.tmp"))


def test_hybrid_retriever_rejects_unrepresentable_scoring_parameters():
    huge_integer = 10 ** 400
    with pytest.raises(ValueError, match="lexical_weight"):
        HybridMemoryRetriever([rec("a", "alpha")], lexical_weight=huge_integer)
    with pytest.raises(ValueError, match="min_score"):
        from optic_core.memory import LexicalMemoryIndex
        LexicalMemoryIndex([rec("a", "alpha")]).search("alpha", min_score=huge_integer)


def test_arxiv_source_rejects_extreme_timeout_as_validation_error():
    import pytest
    from optic_research_agent.arxiv import ArxivSource
    with pytest.raises(ValueError, match="timeout"):
        ArxivSource(timeout=10**1_000)


def test_agent_arxiv_source_validates_inputs_and_normalizes_success(monkeypatch):
    from unittest.mock import patch
    from optic_research_agent.arxiv import ArxivSource
    source = ArxivSource(timeout=3.0, max_response_bytes=10_000)
    for query, limit in (("", 1), ("x" * 2_001, 1), ("query", 0), ("query", True)):
        with pytest.raises(ValueError):
            source.search(query, limit=limit)
    feed = b'''<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><entry><id>https://arxiv.org/abs/2601.01234v1</id><title>Paper</title><summary>Abstract</summary><published>2026-01-01</published><author><name>Author</name></author></entry></feed>'''
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): return None
        def read(self, limit): return feed
    with patch("optic_research_agent.arxiv._open_no_redirect", return_value=Response()):
        result = source.search("memory consolidation")
    assert result[0].item_id == "2601.01234v1"
    assert result[0].authors == ("Author",)


def test_agent_arxiv_source_normalizes_network_and_rejects_bad_feeds(monkeypatch):
    from unittest.mock import patch
    from optic_research_agent.arxiv import ArxivSource
    source = ArxivSource(timeout=2.0, max_response_bytes=1_024)
    with patch("optic_research_agent.arxiv._open_no_redirect", side_effect=OSError("offline")):
        with pytest.raises(RuntimeError, match="arXiv request failed"):
            source.search("memory")
    for payload in (b"x" * 1_025, b"\xff", b"<!DOCTYPE feed><feed/>", b"<html/>"):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return None
            def read(self, limit): return payload
        with patch("optic_research_agent.arxiv._open_no_redirect", return_value=Response()):
            with pytest.raises(ValueError):
                source.search("memory")


def test_sqlite_agent_journal_validates_limits_events_and_idempotency(tmp_path):
    import pytest
    from optic_core.errors import PersistenceError
    from optic_core.runtime import SQLiteAgentJournal
    for kwargs in ({"busy_timeout_ms": True}, {"busy_timeout_ms": 60_001}, {"max_events_per_run": 0}, {"max_events_per_run": True}):
        with pytest.raises(ValueError):
            SQLiteAgentJournal(tmp_path / "bad.sqlite3", **kwargs)
    journal = SQLiteAgentJournal(tmp_path / "limits.sqlite3", max_events_per_run=2)
    for args in (("", 1, "run_started", "x"), ("run", True, "run_started", "x"),
                 ("run", 1, "unknown", "x"), ("run", 1, "run_started", "x" * 2_001)):
        with pytest.raises(ValueError):
            journal.append(*args)
    journal.append("run", 1, "run_started", "start")
    journal.append("run", 1, "run_started", "start")
    with pytest.raises(PersistenceError, match="sequence conflict"):
        journal.append("run", 1, "run_started", "changed")
    journal.append("run", 2, "run_completed", "done")
    with pytest.raises(ValueError, match="outside the configured limit"):
        journal.append("run", 3, "run_stopped", "stopped")
    with pytest.raises(ValueError):
        journal.list_events("run", limit=True)
    with pytest.raises(ValueError):
        journal.list_events(" ")
    assert len(journal.list_events("run")) == 2


def test_sqlite_agent_journal_rejects_unknown_schema(tmp_path):
    import sqlite3
    from contextlib import closing
    import pytest
    from optic_core.errors import PersistenceError
    from optic_core.runtime import SQLiteAgentJournal
    path = tmp_path / "unknown-journal.sqlite3"
    SQLiteAgentJournal(path)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("UPDATE agent_journal_meta SET value='9' WHERE key='schema_version'")
    with pytest.raises(PersistenceError, match="unsupported agent journal schema"):
        SQLiteAgentJournal(path)


def test_sqlite_agent_journal_rejects_unhashable_event_type(tmp_path: Path):
    import pytest
    from optic_core.runtime import SQLiteAgentJournal
    journal = SQLiteAgentJournal(tmp_path / "journal.sqlite3")
    with pytest.raises(ValueError, match="event type"):
        journal.append("run", 1, [], "detail")
