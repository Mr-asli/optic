# OPTIC v0.6.4 — Memory Consolidation Audit Record

## Scope and input identity

- Base archive: `optic-v0.6.3.zip`.
- Base archive SHA-256: `ef3a6a304d5c80afcfdae83d3c03c92998227360ae1f9fa360fe030cecd2b849`.
- The base archive passed ZIP integrity validation before modification.
- This release is limited to episodic-memory consolidation/import conflict handling, release metadata, tests, and documentation.

## Correctness changes

1. Canonical record IDs and generated alias IDs now occupy one global identity namespace during merge/import. A canonical/alias collision, including one alias claimed by two canonical records, raises `PersistenceError` with `code="IDENTITY_COLLISION"`.
2. Replaying a canonical ID compares content identity, source, `created_at`, tags, and user-authored metadata. Any difference raises `METADATA_CONFLICT`; the existing record is not overwritten.
3. Replaying an alias compares its full stored provenance payload (`source`, `created_at`, tags, and user metadata). Exact replay is a no-op; differences raise `PROVENANCE_CONFLICT`.
4. `PersistenceError` now optionally exposes stable diagnostic attributes: `code`, `record_id`, `field`, `previous`, and `incoming`. Existing callers that construct or catch `PersistenceError` without these keyword arguments remain compatible.
5. The reserved `duplicate_provenance` key remains serialized in the existing metadata JSON field for compatibility, but is treated as an engine-maintained ledger and excluded from user metadata comparisons.

## Atomicity and compatibility

- JSON consolidation computes and validates the complete merged state before calling the existing atomic save operation.
- SQLite merge and legacy import use the existing `BEGIN IMMEDIATE` transaction. Conflict exceptions propagate and the transaction rolls back; the import fingerprint marker is not advanced on failure.
- No SQLite schema migration or new column was added.
- Knowledge Store schema v3, `HypothesisStatus`, public knowledge contracts, Runtime, read paths, Research Agent/Monitor separation, and Wake/Consolidation/Dreaming architecture are unchanged.
- No changes were made to `config/interests.toml`.

## MEM-04 — documented design limitation (not fixed)

`MemoryRecord.content_digest` is a normalized semantic-content fingerprint: it intentionally case-folds and collapses whitespace. It is suitable for content deduplication but is not a full-record integrity checksum. It does not authenticate or detect changes to `record_id`, source, timestamp, tags, or metadata, and normalization-equivalent content changes retain the same digest. This remains an explicit design limitation. A future full-record integrity design requires a versioned canonical serialization and a backward-compatible migration strategy; no digest redesign or SQLite migration is part of v0.6.4.

## Validation evidence

The deterministic suite and source coverage were run with `python -m pytest -W error -q --cov=src --cov-report=term-missing --cov-report=json:coverage-clean.json` on CPython 3.13.5, Linux, in the build environment. Results are recorded in `docs/development/VALIDATION-REPORT-0.6.4.md`. The live Ollama integration test remained opt-in and skipped because no endpoint was configured.

Ruff, mypy/ty, Bandit, pip-audit, live Ollama, scholarly APIs, GitHub publishing, Python 3.11/3.12, and hosted CI were not run for this release. These are not represented as passes.
