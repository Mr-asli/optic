import json

import pytest

from optic_research_monitor.errors import ResearchSourceError
from optic_research_monitor.sources.crossref import CrossrefSource, parse_crossref_payload


def test_crossref_payload_normalizes_doi_abstract_and_provenance():
    payload = {
        "message": {
            "items": [
                {
                    "DOI": "10.5555/OPTIC.123",
                    "title": ["Memory and reasoning in adaptive agents"],
                    "author": [{"given": "Ada", "family": "Researcher"}],
                    "published": {"date-parts": [[2026, 2, 3]]},
                    "updated": {"date-parts": [[2026, 2, 4]]},
                    "abstract": "<jats:p>We study <em>memory</em> in agents.</jats:p>",
                    "subject": ["Artificial intelligence"],
                }
            ]
        }
    }
    items = parse_crossref_payload(json.dumps(payload).encode())
    assert len(items) == 1
    assert items[0].id == "10.5555/optic.123"
    assert items[0].summary == "We study memory in agents."
    assert items[0].authors == ["Ada Researcher"]
    assert items[0].published == "2026-02-03"
    assert items[0].source == "Crossref"
    assert items[0].url == "https://doi.org/10.5555/optic.123"


def test_crossref_rejects_invalid_payload_and_bounds_query():
    with pytest.raises(ResearchSourceError):
        parse_crossref_payload(b"not-json")
    with pytest.raises(ValueError):
        CrossrefSource().fetch("x" * 513)


def test_crossref_cli_fetch_builds_snapshot_and_dashboard(monkeypatch, tmp_path):
    from optic_research_monitor.cli import main
    from optic_research_monitor.models import ResearchItem
    from optic_research_monitor.storage import load_snapshot

    item = ResearchItem(
        id="10.5555/optic.integration", title="Memory reasoning agent", summary="Memory reasoning.",
        authors=["A. Author"], published="2026-02-03", updated="2026-02-03",
        url="https://doi.org/10.5555/optic.integration", source="Crossref",
    )
    monkeypatch.setattr(CrossrefSource, "fetch", lambda self, *args, **kwargs: [item])
    result = main(["fetch", "--source", "crossref", "--output-dir", str(tmp_path)])
    snapshot = load_snapshot(tmp_path / "research.json")
    assert result == 0
    assert snapshot["source"] == "Crossref"
    assert (tmp_path / "index.html").is_file()
