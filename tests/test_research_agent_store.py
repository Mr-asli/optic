from __future__ import annotations

from contextlib import closing
import sqlite3
import pytest

from optic_research_agent.models import Assessment, ResearchItem
from optic_research_agent.store import ResearchStore
from optic_research_agent.urls import canonical_url


def _assessment(item_id="p1", url="https://example.org/paper"):
    item = ResearchItem(item_id, "Paper", "Abstract", url, "arXiv")
    return Assessment(item, 0.5, ("memory",), "Summary", "Impact")


def test_research_store_persists_assessments_and_review_history(tmp_path):
    store = ResearchStore(tmp_path / "store.sqlite3")
    store.upsert(_assessment())
    store.set_status("p1", "accepted", reviewer="reviewer", rationale="checked")
    store.set_status("p1", "accepted", reviewer="reviewer", rationale="same state")
    assert store.list_assessments(status="accepted")[0]["status"] == "accepted"
    history = store.list_review_history("p1")
    assert len(history) == 1
    assert history[0]["from_status"] == "candidate"
    assert history[0]["to_status"] == "accepted"
    assert history[0]["reviewer"] == "reviewer"
    with pytest.raises(KeyError):
        store.set_status("missing", "accepted")


def test_research_store_validates_inputs_and_preserves_human_status(tmp_path):
    store = ResearchStore(tmp_path / "validation.sqlite3")
    with pytest.raises(TypeError):
        store.upsert("bad")
    store.upsert(_assessment())
    with pytest.raises(ValueError, match="different URL"):
        store.upsert(_assessment(url="https://example.org/other"))
    for args, kwargs in ((("", "accepted"), {}), (("p1", "bad"), {}), (("p1", "accepted"), {"reviewer": " "}),
                         (("p1", "accepted"), {"rationale": "x" * 10_001})):
        with pytest.raises(ValueError):
            store.set_status(*args, **kwargs)
    with pytest.raises(ValueError):
        store.list_review_history("p1", limit=0)
    with pytest.raises(ValueError):
        store.list_assessments(limit=True)
    with pytest.raises(ValueError):
        store.list_assessments(status="bad")


def test_research_store_migrates_v1_and_rejects_unknown_schema(tmp_path):
    path = tmp_path / "legacy.sqlite3"
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE research_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
        db.execute("INSERT INTO research_meta VALUES('schema_version','1')")
        db.execute("CREATE TABLE research_items(item_id TEXT PRIMARY KEY,payload TEXT NOT NULL,assessment TEXT NOT NULL,status TEXT NOT NULL,updated_at TEXT NOT NULL)")
    ResearchStore(path)
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT value FROM research_meta WHERE key='schema_version'").fetchone()[0] == "2"
    path2 = tmp_path / "future.sqlite3"
    with closing(sqlite3.connect(path2)) as db, db:
        db.execute("CREATE TABLE research_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
        db.execute("INSERT INTO research_meta VALUES('schema_version','99')")
    with pytest.raises(RuntimeError, match="unsupported research database schema"):
        ResearchStore(path2)


def test_research_store_rejects_corrupted_existing_payload(tmp_path):
    store = ResearchStore(tmp_path / "corrupt.sqlite3")
    store.upsert(_assessment())
    with closing(sqlite3.connect(store.path)) as db, db:
        db.execute("UPDATE research_items SET payload='not-json' WHERE item_id='p1'")
    with pytest.raises(RuntimeError, match="integrity validation"):
        store.upsert(_assessment())


def test_research_store_list_rejects_unhashable_status(tmp_path):
    store = ResearchStore(tmp_path / "unhashable-status.sqlite3")
    with pytest.raises(ValueError, match="status"):
        store.list_assessments(status=[])


def _database_snapshot(store, item_id="p1"):
    with closing(sqlite3.connect(store.path)) as db:
        item = db.execute(
            "SELECT payload,assessment,status,updated_at FROM research_items WHERE item_id=?", (item_id,)
        ).fetchone()
        events = db.execute(
            "SELECT event_id,item_id,from_status,to_status,reviewer,rationale,reviewed_at "
            "FROM research_review_events WHERE item_id=? ORDER BY event_id", (item_id,)
        ).fetchall()
    return item, events


@pytest.mark.parametrize("status", ("reviewed", "accepted", "rejected", "deferred"))
def test_research_store_rejects_evidence_replacement_after_human_review(tmp_path, status):
    store = ResearchStore(tmp_path / f"protected-{status}.sqlite3")
    store.upsert(_assessment())
    store.set_status("p1", status, reviewer="reviewer", rationale="Evidence reviewed.")
    before = _database_snapshot(store)

    changed = _assessment()
    changed_item = ResearchItem(
        changed.item.item_id, "Changed title", changed.item.abstract, changed.item.url,
        changed.item.source, changed.item.published_at, changed.item.authors, changed.item.metadata,
    )
    changed = Assessment(changed_item, 0.8, ("new-topic",), "New summary", "New impact")
    with pytest.raises(ValueError, match="cannot replace evidence"):
        store.upsert(changed)

    assert _database_snapshot(store) == before
    assert store.list_review_history("p1")[0]["to_status"] == status


@pytest.mark.parametrize(
    "field,changed_value",
    [
        ("title", "Changed title"),
        ("abstract", "Changed abstract"),
        ("source", "different-source"),
        ("published_at", "2030-01-01"),
        ("authors", ("New Author",)),
        ("metadata", {"revision": 2}),
    ],
)
def test_research_store_human_decision_protects_every_evidence_field(tmp_path, field, changed_value):
    store = ResearchStore(tmp_path / f"protected-field-{field}.sqlite3")
    original = _assessment()
    store.upsert(original)
    store.set_status("p1", "accepted", reviewer="reviewer", rationale="Reviewed.")
    before = _database_snapshot(store)

    changed_item = ResearchItem(
        original.item.item_id,
        changed_value if field == "title" else original.item.title,
        changed_value if field == "abstract" else original.item.abstract,
        original.item.url,
        changed_value if field == "source" else original.item.source,
        changed_value if field == "published_at" else original.item.published_at,
        changed_value if field == "authors" else original.item.authors,
        changed_value if field == "metadata" else original.item.metadata,
    )
    changed = Assessment(changed_item, 0.8, (), "Summary", "Impact")
    with pytest.raises(ValueError, match="cannot replace evidence"):
        store.upsert(changed)
    assert _database_snapshot(store) == before


def test_research_store_allows_candidate_evidence_update(tmp_path):
    store = ResearchStore(tmp_path / "candidate-update.sqlite3")
    store.upsert(_assessment())
    changed_item = ResearchItem("p1", "Updated paper", "Updated abstract", "https://example.org/paper", "arXiv")
    store.upsert(Assessment(changed_item, 0.8, (), "Updated summary", "Updated impact"))
    result = store.list_assessments()[0]
    assert result["item"]["title"] == "Updated paper"
    assert result["status"] == "candidate"


@pytest.mark.parametrize("status", ("reviewed", "accepted", "rejected", "deferred"))
def test_research_store_same_url_refresh_is_a_true_noop_for_human_status(tmp_path, status):
    store = ResearchStore(tmp_path / f"same-url-refresh-{status}.sqlite3")
    original = _assessment(url="https://example.org/paper")
    store.upsert(original)
    store.set_status("p1", status, reviewer="reviewer", rationale="Reviewed.")
    before = _database_snapshot(store)

    refreshed = Assessment(
        original.item, 0.9, ("reasoning",),
        "Refreshed summary", "Refreshed impact",
    )
    store.upsert(refreshed)

    assert _database_snapshot(store) == before


def test_research_store_upsert_cannot_change_status(tmp_path):
    store = ResearchStore(tmp_path / "upsert-status-guard.sqlite3")
    before = _database_snapshot(store)
    non_candidate = Assessment(_assessment().item, 0.5, (), "Summary", "Impact", status="accepted")
    with pytest.raises(ValueError, match="set_status"):
        store.upsert(non_candidate)
    assert _database_snapshot(store) == before


def test_research_store_rejects_url_replacement_after_human_review_atomically(tmp_path):
    store = ResearchStore(tmp_path / "protected-url.sqlite3")
    store.upsert(_assessment())
    store.set_status("p1", "accepted", reviewer="reviewer", rationale="Reviewed.")
    before = _database_snapshot(store)
    with pytest.raises(ValueError, match="different URL"):
        store.upsert(_assessment(url="https://example.org/replacement"))
    assert _database_snapshot(store) == before



@pytest.mark.parametrize("status", ("reviewed", "accepted", "rejected", "deferred"))
def test_research_store_equivalent_url_is_a_true_noop_for_human_status(tmp_path, status):
    store = ResearchStore(tmp_path / f"human-url-noop-{status}.sqlite3")
    original = _assessment(url="https://example.org/paper")
    store.upsert(original)
    store.set_status("p1", status, reviewer="reviewer", rationale="Reviewed.")
    before = _database_snapshot(store)

    equivalent = _assessment(url="HTTPS://EXAMPLE.ORG/paper/#different-fragment")
    store.upsert(equivalent)

    assert _database_snapshot(store) == before


@pytest.mark.parametrize("status", ("reviewed", "accepted", "rejected", "deferred"))
def test_equivalent_url_with_changed_evidence_is_rejected_atomically(tmp_path, status):
    store = ResearchStore(tmp_path / f"changed-evidence-{status}.sqlite3")
    original = _assessment(url="https://example.org/paper")
    store.upsert(original)
    store.set_status("p1", status, reviewer="reviewer", rationale="Reviewed.")
    before = _database_snapshot(store)

    equivalent = _assessment(
        url="HTTPS://EXAMPLE.ORG/paper/#different-fragment"
    )
    changed_item = ResearchItem(
        equivalent.item.item_id,
        "Changed title",
        "Changed abstract",
        equivalent.item.url,
        "different-source",
        "2035-01-01",
        ("Changed Author",),
        {"revision": 2},
    )
    changed = Assessment(
        changed_item,
        0.99,
        ("changed-topic",),
        "Changed summary",
        "Changed impact",
        risks=("changed risk",),
        suggested_experiments=("changed experiment",),
        confidence=0.95,
        created_at="2035-01-01T00:00:00+00:00",
    )

    with pytest.raises(ValueError, match="cannot replace evidence"):
        store.upsert(changed)

    assert _database_snapshot(store) == before


def test_research_store_candidate_accepts_canonical_equivalent_url_update(tmp_path):
    store = ResearchStore(tmp_path / "candidate-canonical-url.sqlite3")
    store.upsert(_assessment(url="https://example.org/paper"))
    updated = _assessment(url="HTTPS://EXAMPLE.ORG/paper/#new-fragment")

    store.upsert(updated)

    record = store.list_assessments()[0]
    assert record["item"]["url"] == updated.item.url
    assert record["status"] == "candidate"


@pytest.mark.parametrize(
    "url",
    ("file:///tmp/paper", "https://[::1", "https://user:pass@example.org/paper", "https://example.org:bad/paper"),
)
def test_research_store_invalid_url_is_rejected_atomically(tmp_path, url):
    store = ResearchStore(tmp_path / "invalid-url-atomicity.sqlite3")
    store.upsert(_assessment())
    before = _database_snapshot(store)
    invalid = _assessment(url=url)

    with pytest.raises(ValueError, match="invalid"):
        store.upsert(invalid)

    assert _database_snapshot(store) == before

    new_store = ResearchStore(tmp_path / "invalid-new-url.sqlite3")
    with pytest.raises(ValueError, match="invalid"):
        new_store.upsert(invalid)
    assert new_store.list_assessments() == []


def test_shared_canonical_url_policy_preserves_query_and_existing_normalization():
    assert canonical_url("HTTPS://EXAMPLE.ORG/paper///?q=1#section") == (
        "https://example.org/paper?q=1"
    )
    with pytest.raises(ValueError, match=r"HTTP\(S\)"):
        canonical_url("https://[::1")


@pytest.mark.parametrize(
    "url",
    [
        " https://example.org/paper",
        "https://example.org/paper ",
        "https://exa mple.org/paper",
        "https://example.org/a b",
        "https://example.org/\tpaper",
        "https://example.org/\npaper",
        "https://example.org/\rpaper",
        "https://example.org/\x00paper",
        "https://example.org/\x7fpaper",
        "https://example.org/\u00a0paper",
    ],
)
def test_canonical_url_rejects_raw_whitespace_and_control_characters(url):
    with pytest.raises(ValueError):
        canonical_url(url)


def test_canonical_url_preserves_percent_encoded_whitespace():
    assert canonical_url("https://example.org/a%20b") == (
        "https://example.org/a%20b"
    )

def test_research_store_schema_version_remains_two_after_url_changes(tmp_path):
    store = ResearchStore(tmp_path / "schema-v2-url.sqlite3")
    store.upsert(_assessment())
    store = ResearchStore(store.path)
    store.upsert(_assessment(url="HTTPS://EXAMPLE.ORG/paper/#fragment"))
    with closing(sqlite3.connect(store.path)) as db:
        version = db.execute(
            "SELECT value FROM research_meta WHERE key='schema_version'"
        ).fetchone()[0]
    assert version == "2"
    assert ResearchStore.SCHEMA_VERSION == 2

def test_research_store_upsert_status_guard_preserves_existing_candidate(tmp_path):
    store = ResearchStore(tmp_path / "upsert-status-existing.sqlite3")
    store.upsert(_assessment())
    before = _database_snapshot(store)
    non_candidate = Assessment(_assessment().item, 0.5, (), "Summary", "Impact", status="deferred")
    with pytest.raises(ValueError, match="set_status"):
        store.upsert(non_candidate)
    assert _database_snapshot(store) == before


def test_invalid_assessment_construction_leaves_store_and_review_history_unchanged(tmp_path):
    store = ResearchStore(tmp_path / "invalid-assessment-atomicity.sqlite3")
    store.upsert(_assessment())
    store.set_status("p1", "accepted", reviewer="reviewer", rationale="Reviewed.")
    before = _database_snapshot(store)
    with pytest.raises(TypeError, match="status"):
        Assessment(_assessment().item, 0.5, (), "Summary", "Impact", status=[])
    assert _database_snapshot(store) == before


def test_store_connection_remains_usable_after_rejected_evidence_update(tmp_path):
    store = ResearchStore(tmp_path / "rollback-connection-health.sqlite3")
    store.upsert(_assessment())
    store.set_status("p1", "accepted", reviewer="reviewer", rationale="Reviewed.")
    with pytest.raises(ValueError, match="cannot replace evidence"):
        store.upsert(Assessment(
            ResearchItem("p1", "Changed", "Abstract", "https://example.org/paper", "arXiv"),
            0.8, (), "Summary", "Impact",
        ))
    store.set_status("p1", "deferred", reviewer="second-reviewer", rationale="Needs replication.")
    assert store.list_assessments()[0]["status"] == "deferred"
    assert [entry["to_status"] for entry in store.list_review_history("p1")] == ["deferred", "accepted"]
