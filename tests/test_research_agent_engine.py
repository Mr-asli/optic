from __future__ import annotations

from contextlib import closing
import sqlite3

import pytest
from optic_research_agent.engine import ResearchAgent
from optic_research_agent.models import Assessment, ProjectProfile, ResearchItem
from optic_research_agent.store import ResearchStore


def _profile(**kwargs):
    values = dict(project_id="optic", mission="Build cognitive systems", research_areas=("memory", "reasoning"))
    values.update(kwargs)
    return ProjectProfile(**values)


def _item(item_id="p1", url="https://example.org/paper"):
    return ResearchItem(item_id, "Memory research", "A study of memory and reasoning.", url, "test")


class Source:
    name = "source"
    def __init__(self, items): self.items = items
    def search(self, query, *, limit=20): return self.items[:limit]


def test_research_agent_validates_construction_and_query_planning(tmp_path):
    store = ResearchStore(tmp_path / "agent.sqlite3")
    profile = _profile()
    for args, kwargs in ((("bad", [], store), {}), ((profile, [], object()), {}),
                         ((profile, [object()], store), {}), ((profile, [], store), {"max_sources": 0}),
                         ((profile, [], store), {"max_items_per_source": True}),
                         ((profile, [], store), {"min_relevance": float("nan")})):
        with pytest.raises((TypeError, ValueError)):
            ResearchAgent(*args, **kwargs)
    agent = ResearchAgent(_profile(research_areas=(), open_questions=()), [], store)
    assert agent.plan_queries() == ("Build cognitive systems",)
    with pytest.raises(ValueError):
        agent.plan_queries(max_queries=0)
    with pytest.raises(ValueError):
        agent.run("")


def test_research_agent_rejects_bad_source_results_and_conflicting_ids(tmp_path):
    store = ResearchStore(tmp_path / "source-errors.sqlite3")
    profile = _profile()
    class BadSequence:
        def search(self, query, *, limit): return iter([_item()])
    with pytest.raises(TypeError, match="bounded sequence"):
        ResearchAgent(profile, [BadSequence()], store).run("memory")
    class TooMany:
        def search(self, query, *, limit): return [_item(str(i)) for i in range(limit + 1)]
    with pytest.raises(ValueError, match="exceeded"):
        ResearchAgent(profile, [TooMany()], store, max_items_per_source=2).run("memory")
    conflicting = Source([_item("same", "https://example.org/a"), _item("same", "https://example.org/b")])
    with pytest.raises(ValueError, match="conflicting canonical URLs"):
        ResearchAgent(profile, [conflicting], store).run("memory")
    with pytest.raises(ValueError, match=r"HTTP\(S\)"):
        ResearchAgent(profile, [Source([_item("bad", "file:///tmp/a")])], store).run("memory")


def test_research_agent_analyst_results_are_validated_and_filtered(tmp_path):
    store = ResearchStore(tmp_path / "analyst.sqlite3")
    item = _item()
    class WrongAnalyst:
        def assess(self, profile, item): return "not assessment"
    with pytest.raises(ValueError, match="invalid or mismatched"):
        ResearchAgent(_profile(), [Source([item])], store, WrongAnalyst()).run("memory")
    class MismatchedAnalyst:
        def assess(self, profile, item):
            other = _item("different")
            return Assessment(other, 0.9, (), "summary", "impact")
    with pytest.raises(ValueError, match="invalid or mismatched"):
        ResearchAgent(_profile(), [Source([item])], store, MismatchedAnalyst()).run("memory")
    class LowAnalyst:
        def assess(self, profile, item): return Assessment(item, 0.0, (), "summary", "impact")
    assert ResearchAgent(_profile(), [Source([item])], store, LowAnalyst(), min_relevance=0.1).run("memory") == []


def test_research_agent_cycle_deduplicates_and_keeps_best_assessment(tmp_path):
    store = ResearchStore(tmp_path / "cycle.sqlite3")
    shared = _item()
    agent = ResearchAgent(_profile(), [Source([shared])], store)
    results = agent.run_cycle(max_queries=2)
    assert len(results) == 1
    assert results[0].status == "candidate"


def test_research_agent_cycle_deduplicates_canonical_equivalent_urls(tmp_path):
    store = ResearchStore(tmp_path / "cycle-canonical.sqlite3")
    first = _item("p1", "HTTPS://EXAMPLE.ORG/paper/#first")
    second = _item("p2", "https://example.org/paper/")

    class QuerySource:
        name = "query-source"

        def search(self, query, *, limit=20):
            return [first] if query == "memory" else [second]

    agent = ResearchAgent(
        _profile(research_areas=(), open_questions=("memory", "reasoning")),
        [QuerySource()],
        store,
    )

    results = agent.run_cycle(max_queries=2)

    assert len(results) == 1
    assert results[0].item.url == first.url


@pytest.mark.parametrize(
    "changes",
    [
        {"item_id": "different"},
        {"source": "another-source"},
        {"url": "https://example.org/other"},
        {"title": "Rewritten title"},
        {"abstract": "Rewritten abstract"},
        {"published_at": "2030-01-01"},
        {"authors": ("Different Author",)},
        {"metadata": {"revision": 2}},
    ],
    ids=("item-id", "source", "url", "title", "abstract", "published-at", "authors", "metadata"),
)
def test_research_agent_rejects_analyst_evidence_rewrites(tmp_path, changes):
    from dataclasses import replace

    store = ResearchStore(tmp_path / "analyst-evidence-rewrite.sqlite3")
    original = _item()

    class RewritingAnalyst:
        def assess(self, profile, item):
            changed_item = replace(item, **changes)
            return Assessment(changed_item, 0.9, (), "summary", "impact")

    agent = ResearchAgent(_profile(), [Source([original])], store, RewritingAnalyst())
    with pytest.raises(ValueError, match="invalid or mismatched assessment"):
        agent.run("memory")
    assert store.list_assessments() == []


def test_research_agent_accepts_canonically_equivalent_analyst_url(tmp_path):
    from dataclasses import replace

    store = ResearchStore(tmp_path / "analyst-canonical-url.sqlite3")
    original = _item(url="https://example.org/paper")

    class CanonicalEquivalentAnalyst:
        def assess(self, profile, item):
            equivalent = replace(item, url="HTTPS://EXAMPLE.ORG/paper/")
            return Assessment(equivalent, 0.9, (), "summary", "impact")

    results = ResearchAgent(_profile(), [Source([original])], store, CanonicalEquivalentAnalyst()).run("memory")
    assert len(results) == 1
    assert results[0].item.url == "https://example.org/paper"
    assert store.list_assessments()[0]["item"]["url"] == "https://example.org/paper"



def test_research_agent_preserves_original_source_url_and_deduplicates_equivalent_urls(tmp_path):
    store = ResearchStore(tmp_path / "source-url-provenance.sqlite3")
    first = _item("p1", "HTTPS://EXAMPLE.ORG/paper/#source-fragment")
    second = _item("p2", "https://example.org/paper/")
    agent = ResearchAgent(_profile(), [Source([first]), Source([second])], store)

    results = agent.run("memory")

    assert len(results) == 1
    assert results[0].item.item_id == "p1"
    assert results[0].item.url == first.url
    stored = store.list_assessments()
    assert len(stored) == 1
    assert stored[0]["item"]["url"] == first.url


def test_research_agent_rejects_invalid_analyst_url_without_persisting(tmp_path):
    from dataclasses import replace

    store = ResearchStore(tmp_path / "invalid-analyst-url.sqlite3")
    original = _item()

    class InvalidUrlAnalyst:
        def assess(self, profile, item):
            return Assessment(replace(item, url="file:///tmp/paper"), 0.9, (), "summary", "impact")

    with pytest.raises(ValueError, match="invalid or mismatched"):
        ResearchAgent(_profile(), [Source([original])], store, InvalidUrlAnalyst()).run("memory")
    assert store.list_assessments() == []

def _raw_store_snapshot(store, item_id):
    with closing(sqlite3.connect(store.path)) as db:
        item = db.execute(
            "SELECT payload,assessment,status,updated_at FROM research_items WHERE item_id=?", (item_id,)
        ).fetchone()
        events = db.execute(
            "SELECT event_id,item_id,from_status,to_status,reviewer,rationale,reviewed_at "
            "FROM research_review_events WHERE item_id=? ORDER BY event_id", (item_id,)
        ).fetchall()
    return item, events


def test_analyst_evidence_rewrite_does_not_mutate_existing_reviewed_record(tmp_path):
    from dataclasses import replace

    store = ResearchStore(tmp_path / "analyst-atomicity.sqlite3")
    original = _item()
    store.upsert(Assessment(original, 0.5, (), "Original summary", "Original impact"))
    store.set_status("p1", "accepted", reviewer="reviewer", rationale="Reviewed.")
    before = _raw_store_snapshot(store, "p1")

    class RewritingAnalyst:
        def assess(self, profile, item):
            return Assessment(replace(item, title="Altered after review"), 0.9, (), "Summary", "Impact")

    with pytest.raises(ValueError, match="modified source evidence"):
        ResearchAgent(_profile(), [Source([original])], store, RewritingAnalyst()).run("memory")
    assert _raw_store_snapshot(store, "p1") == before
