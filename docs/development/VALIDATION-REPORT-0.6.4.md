# OPTIC v0.6.4 — Validation Report

## Source identity

- Base archive: `optic-v0.6.3.zip`.
- Base SHA-256: `ef3a6a304d5c80afcfdae83d3c03c92998227360ae1f9fa360fe030cecd2b849`.
- ZIP integrity check: passed before modification.
- No Git commit SHA is asserted; the supplied archive does not provide authoritative repository commit metadata.

## Automated tests and coverage

| Measurement | Result |
|---|---:|
| Passed | **369** |
| Skipped | **1** |
| Failed | **0** |
| Statements | 5,325 |
| Covered statements | 4,984 |
| Missing statements | 341 |
| Source files measured | 82 |
| Line/statement coverage | **93.5962% (94% displayed)** |

Command:

```bash
python -m pytest -W error -q \
  --cov=src \
  --cov-report=term-missing \
  --cov-report=json:coverage-clean.json
```

The run completed in 23.03 seconds on CPython 3.13.5, Linux. `-W error` was active. `python -m compileall -q src tests` also passed.

The single skipped test is `tests/integration/test_ollama_live.py`, which requires `OPTIC_TEST_OLLAMA_URL`. It is not evidence of live Ollama compatibility.

## Memory-specific coverage

| Module | Statements | Missed | Coverage |
|---|---:|---:|---:|
| `optic_core/memory/consolidation.py` | 198 | 9 | **95%** |
| `optic_core/memory/sqlite_store.py` | 145 | 9 | **94%** |
| `optic_core/memory/migrations.py` | 49 | 4 | **92%** |

New regression tests cover:

- Canonical/alias collisions in both ordering permutations.
- A single alias claimed by two canonical records.
- Canonical metadata, tags, and timestamp conflicts.
- Alias provenance metadata, tags, and timestamp conflicts.
- Exact canonical replay and exact alias replay idempotency.
- JSON/SQLite policy parity.
- Structured error diagnostics.
- SQLite legacy-import rollback, including ensuring the import marker is not advanced after a conflict.

The JSON and SQLite paths share `_merge_records`; JSON writes only after a successful merge, while SQLite uses its existing transaction.

## Compatibility review

- Package and four import-package versions are synchronized at `0.6.4`.
- No SQLite memory schema change or migration was added.
- Knowledge Store schema v3, public knowledge contracts, `HypothesisStatus`, Runtime, read paths, and Wake/Consolidation/Dreaming architecture remain unchanged.
- `duplicate_provenance` remains in the existing metadata serialization for backward compatibility, but is treated as a reserved engine-maintained ledger in conflict comparisons.
- MEM-04 is documented, not fixed: `content_digest` remains a semantic deduplication fingerprint rather than a full-record integrity digest.

CLI smoke checks passed with `PYTHONPATH=src`: `python -m optic_research_monitor --help` and `python -m optic_research_agent.cli --help`. Distribution metadata and all four package `__version__` values were confirmed synchronized at `0.6.4`.

## Not run / not established

- The run was on Linux CPython 3.13.5, not the user's Termux CPython 3.13.13 environment. A repeat on Termux is required before treating the platform-specific validation as reproduced there.
- Ruff, mypy/ty, Bandit, and pip-audit were not run.
- Wheel build and clean wheel installation were not run.
- Live Ollama, arXiv, Crossref, OpenAlex, Semantic Scholar, and GitHub publishing were not exercised.
- Python 3.11/3.12 and hosted GitHub Actions were not run.
- 94% coverage is not proof of complete branch/error-path coverage or absence of defects.

## Operational guidance

Back up existing memory databases before deployment. No schema migration is expected, but retain the backup for rollback. Extract the archive into a clean directory, verify `RELEASE-MANIFEST-0.6.4.sha256`, install in a fresh virtual environment, verify all four import origins, then run the test command above. Do not extract over a working tree with uncommitted changes.
