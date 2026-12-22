# OPTIC Architecture Overview

## Purpose

This document describes the implemented baseline and the intended direction. It distinguishes code that exists from architectural boundaries reserved for future work.

## System context

```text
Human / Developer
      |
      +------------------------------+
      |                              |
      v                              v
OPTIC Core                      Research Monitor
  |                              |
  +-- Contracts                  +-- ResearchSource protocol
  +-- Runtime                    +-- arXiv + Crossref adapters
  |    +-- ModelAdapter           +-- keyword triage
  |         +-- Mock adapter      +-- versioned JSON snapshot
  |                              +-- offline HTML dashboard
  +-- Memory                     +-- optional GitHub Issue publisher
       +-- Wake                         |
       +-- Consolidation                v
       +-- Dreaming                 Human review
```

The Research Monitor is a sibling utility, not a core subsystem. It has no import or runtime dependency on `optic_core` and receives no memory access.

## Dependency rules

1. Contracts are dependency-light and provider-neutral.
2. Runtime depends on contracts and an adapter protocol, not a vendor SDK.
3. Adapters depend on contracts and translate external details at the boundary.
4. Wake is transient and bounded; it does not write durable state.
5. Consolidation owns explicit durable promotion and provenance.
6. Dreaming emits candidate proposals only; it cannot call the store's save method.
7. Research Monitor depends only on public metadata sources and local output paths.
8. GitHub publishing is optional and has Issues-only permissions.

## Implemented modules

| Module | Current behavior | Known boundary |
|---|---|---|
| `optic_core.contracts` | Typed immutable request/result/memory/proposal records | Contracts will evolve; versioning is not yet required for persisted core records beyond store schema v1 |
| `optic_core.config` | Validates environment configuration | Does not auto-load `.env` or remote configuration |
| `optic_core.runtime` | Composition root wires settings, Wake, store, consolidation, dreaming, and one adapter into a runtime | No tools, streaming, retries, cancellation, or planning |
| `optic_core.adapters` | Protocol plus deterministic mock | No production provider integration |
| `optic_core.memory.wake` | Thread-safe bounded transient queue by count and characters | No learned relevance or automatic promotion |
| `optic_core.memory.consolidation` | JSON compatibility store plus transactional SQLite/WAL store; provenance-preserving merge is atomic across processes on SQLite | No semantic conflict resolution or automatic backup policy |
| `optic_core.memory.retrieval` | Deterministic lexical index plus optional host-injected hybrid embedding ranking | No bundled embedding model, vector persistence, or calibrated semantic quality |
| `optic_core.memory.dreaming` | Candidate proposals from shared explicit tags | Heuristic association only, not learning or insight |
| `optic_core.agent` | Bounded synchronous plan/act/observe loop with strict actions and explicit tool approvals | No durable checkpoints, cancellation, sandboxing, or long-horizon reasoning |
| `optic_core.evaluation` | Deterministic phrase-presence smoke checks | Not a cognitive capability benchmark |
| `optic_core.observability` | Optional JSON log formatter and safe default setup | Host applications still own log retention and access |
| `optic_research_monitor` | arXiv/Crossref retrieval, keyword triage, snapshots, dashboard, optional issue publisher | No semantic paper analysis or code execution |
| `optic_research_agent` | Independent project-profile research agenda, read-only arXiv adapter, evidence triage, SQLite persistence, human review | No validated scientific reasoning, full-text verification, or project mutation |

## Execution lifecycle

`Orchestrator.execute(TaskRequest)` checks the prompt/context character budget, builds a `ModelRequest`, invokes the adapter once, and returns a `TaskResult`. Adapter exceptions are logged by exception type at the application boundary, while the public result contains a generic message so provider exception text and credentials are not accidentally exposed to callers.

Automatic retries are intentionally absent. A retry can duplicate billable or stateful provider operations unless idempotency semantics are explicitly defined by an adapter.

## Memory lifecycle

- Wake accepts a record into a bounded deque (64 items and 24,000 characters by default) and evicts oldest entries when limits are exceeded. The orchestrator can read a Wake snapshot when one is explicitly injected.
- Consolidation reads existing records, deduplicates by record ID and normalized content digest, and retains duplicate-source provenance. JSON remains an atomic replacement compatibility store. SQLite adds a transactional merge (`BEGIN IMMEDIATE`) so concurrent consolidators serialize across processes; default bounds are 100,000 records and 250 million content characters.
- Dreaming compares explicit tags across at most 256 input records and returns at most 20 candidate hypotheses by default. The caller must review and separately decide whether any source records should be consolidated.

The baseline does not automatically transfer Wake records into Consolidation or Dreaming results into durable memory. Hybrid retrieval combines lexical rank with a host-injected embedder; embedding generation is not bundled, and no vector index is persisted.

## Persistence and compatibility

Research Monitor snapshots and the JSON memory store use schema version 1. JSON writes use a same-directory temporary file, flush/fsync, then `os.replace`. SQLite memory and research databases use explicit schema-version metadata, WAL journaling, full synchronous durability, bounded records, and transaction boundaries. SQLite consolidation serializes writers; JSON remains intended for a single writer.

Any future schema change must include a migration plan, compatibility tests, and rollback guidance before release.

## Future extension points

- Production `ModelAdapter` implementations with bounded timeouts, authentication isolation, capability declarations, and contract tests.
- Pluggable persistent stores behind an explicit repository protocol.
- Durable embedding/vector-index lifecycle, measured relevance calibration, semantic conflict review, backup/restore, and forgetting policies.
- M3 checkpoints, cancellation, isolated tool processes, idempotency, and comparative long-horizon evaluations.
- Retrieval and evaluation interfaces with measured relevance and provenance.
- Additional read-only `ResearchSource` adapters.
- Semantic research triage only when its model, cost, privacy, failure, and evaluation behavior are documented.

These are extension points, not implemented features.
