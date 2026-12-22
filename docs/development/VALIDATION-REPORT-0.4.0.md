# OPTIC 0.4.0 Validation Report

## Scope

This release is based on the 0.3.0 archive. M0/M1 implementation modules and approved branding assets were retained; changes target M2/M3 hardening, independent Research Agent implementation, packaging, documentation, and regression tests.

## Automated results

- `python -m pytest -q`: **83 passed**.
- `python -m compileall -q src tests`: passed.
- `optic-research validate examples/research.json`: valid snapshot, 3 records, schema v1.
- `optic-research-agent --help`: passed.
- `pip wheel . --no-deps --no-build-isolation`: wheel built successfully (`optic_research_monitor-0.4.0-py3-none-any.whl`).
- Ruff and Mypy were not available in the build environment and were not run.
- No live arXiv request or external model call was made. Network behavior was validated with deterministic mocked responses only.

## M2 delivered

- Thread-safe bounded transient Wake memory.
- Retained atomic JSON store for backward compatibility.
- Added SQLite/WAL storage with schema version checks, full synchronous durability, bounded reads/writes, integrity check, and explicit transactional merge.
- Consolidation uses a single `BEGIN IMMEDIATE` transaction on SQLite so independent writer processes do not perform a load/modify/save race; duplicate provenance and conflicting-ID checks remain deterministic.
- Added lexical retrieval and a hybrid retrieval interface that combines normalized lexical rank with a host-injected embedding backend. The package does not download models or claim calibrated semantic retrieval.

## M3 delivered

- Hardened the synchronous bounded plan/act/observe loop.
- Strict action schema, explicit tool allow-list, approval gate, bounded JSON arguments/output/context, and normalized adapter/tool failures.
- Memory and tool observations remain untrusted context.
- Optional append-only SQLite event journal records bounded audit events and refuses tool execution when the pre-action journal write fails. Ambiguous post-action journal failure is surfaced explicitly.
- No arbitrary shell/code tool is included.

## Independent Research Agent delivered

- New `optic_research_agent` package with no import dependency on `optic_core` or the Research Monitor.
- Independent project profile, source and analyst protocols, read-only arXiv adapter, project-question query planning, bounded evidence assessment, SQLite persistence, and human review states.
- CLI supports `run`, `list`, and `review`.
- Default assessment is lexical triage with deliberately low confidence. It does not verify scientific claims, execute code, or modify repository files.

## Remaining limitations

- M2: no bundled embedding model, durable vector index, calibrated semantic relevance, semantic contradiction resolution, learned consolidation, automatic forgetting policy, or tested backup/restore workflow.
- M3: no resumable checkpoints, cancellation, enforceable in-process tool timeouts, idempotency/replay, process sandboxing, multi-agent coordination, or demonstrated long-horizon reliability. The journal is audit-only. A blocked Python handler cannot safely be terminated by this synchronous runtime.
- Research Agent: built-in source is arXiv metadata only; no full-text extraction, citation graph, systematic-review protocol, validated scientific analyst, or autonomous code changes. A model analyst must be independently evaluated before use.
- No AGI capability is claimed.
