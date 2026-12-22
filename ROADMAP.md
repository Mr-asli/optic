# OPTIC Development Roadmap

## Vision and status discipline

OPTIC is a long-term research and engineering effort toward increasingly general cognition. The roadmap separates conventional software deliverables from open scientific questions. It is not a prediction that AGI will be achieved by this architecture.

Status labels describe evidence, not ambition:

- **Implemented baseline** — code exists and has automated tests for its stated scope.
- **In progress** — implementation exists but acceptance evidence is incomplete.
- **Research-dependent** — feasibility or effectiveness requires experiments or scientific advances.
- **Not started** — no implementation is claimed.

## M0 — Engineering foundations

**Current status: Implemented baseline; continue hardening.**

Deliverables: Python packaging; validated environment settings; shared error types; logging boundary; deterministic tests; CI; security policy; contributor workflow; architecture documentation.

Acceptance: clean install on supported Python versions, deterministic test suite, validated configuration, CI checks, documented setup and known limitations.

## M1 — Model-agnostic reasoning interfaces

**Current status: Expanded prototype; production qualification incomplete.**

Deliverables: typed task/request/response contracts; adapter protocol; deterministic mock adapter; task lifecycle result; context budget; normalized adapter failure result.

Acceptance: mock execution without credentials; provider-neutral public contract; bounded context; adapter failure isolation; tests for success, failure, and limit conditions.

Implemented additionally: optional OpenAI-compatible Chat Completions adapter and a bounded experimental planner/tool loop. Not yet implemented: token-aware budgeting, streaming, cancellation, safe retry/idempotency policy, and provider-specific capability negotiation. Retries are intentionally not automatic because request idempotency is not established.

## M2 — Memory and orchestration foundations

**Current status: Expanded engineering baseline; semantic quality and long-running adaptation remain research-dependent.**

Implemented: bounded thread-safe Wake memory; atomic versioned JSON persistence for backward compatibility; transactional SQLite persistence with WAL, full synchronous durability, schema checks, bounded records, integrity checks, and cross-process serialized consolidation; deterministic ID/content deduplication with provenance; candidate-only tag-overlap Dreaming; lexical retrieval; and an injected-embedder hybrid retrieval interface with normalized lexical/semantic score components.

Safety boundaries: no embedding model is downloaded or selected implicitly; vector generation is injected by the host. Embeddings are not persisted or incrementally indexed by the core. SQLite is the recommended store for concurrent writers; JSON remains supported as a simple single-writer format. `save()` is replacement semantics; use `Consolidator`/transactional `merge()` for safe concurrent merges.

Remaining work: empirical embedding model selection, durable vector-index lifecycle, calibrated relevance, semantic contradiction detection, human-reviewed memory correction, long-term forgetting/retention policy, backup/restore tooling, and multi-process stress testing across operating systems. These are not claimed complete without evidence.

## M3 — Integrated cognitive processes

**Current status: Hardened bounded synchronous agent runtime; not a complete autonomous cognitive architecture.**

Implemented: bounded plan/act/observe loop; strict JSON action validation; explicit host-registered tool allow-list; approval gate; argument/output/context limits; memory retrieval injection; generic adapter/tool failure handling; untrusted treatment of retrieved memories and tool observations; and optional append-only SQLite audit journaling. Journal intent is recorded before tool execution; if a tool runs but its completion cannot be journaled, the runtime returns an ambiguous-outcome status and warns against blind retry. Tool execution is synchronous and only trusted host handlers are invoked.

Remaining work: durable run checkpoints, cancellation, enforceable per-tool process isolation/timeouts, idempotency contracts, recovery after ambiguous external side effects, multi-agent coordination, long-horizon planning, and benchmarked gains over baselines. Python cannot safely terminate arbitrary in-process tool handlers; timeout claims are intentionally not made. M3 acceptance still requires reproducible comparative evaluation and documented failure cases.

## Independent Research & Development Agent

**Current status: Standalone research workflow implemented; scientific reasoning quality remains unvalidated.**

The separate `optic_research_agent` package owns its own contracts, project profile, source protocol, arXiv read-only adapter, SQLite evidence store, relevance assessment pipeline, query planning from project research questions, cycle execution, and human review states. It does not import or require `optic_core`, does not modify project files, and cannot execute retrieved code. Optional analyst implementations can be injected without binding the agent to a specific model provider. Its built-in baseline uses transparent lexical overlap and explicitly low confidence; this is triage, not semantic scientific judgment.

## M4 — Adaptive and persistent cognition

**Current status: Research-dependent; not implemented.**

Research questions: Which feedback signals support robust adaptation? How can changes to persistent state remain traceable, reversible, and safe? How should longitudinal regressions be detected?

Any adaptation must be observable, bounded, auditable, and evaluated over time. No uncontrolled self-modification is part of the current implementation.

## M5 — Generality and AGI-oriented evaluation

**Current status: Research-dependent; not implemented.**

Focus: cross-domain generalization, transfer to unfamiliar tasks, long-horizon reliability, robustness, knowledge integration, and consistent evaluation methodology.

No benchmark score or feature list alone establishes AGI. Claims require broad, independently reproducible evidence and explicit limitations.

## Cross-cutting requirements

Every milestone must address:

- Interface and data-contract compatibility.
- Threat modeling and least-privilege access.
- Failure modes, timeouts, bounded resource use, and recovery behavior.
- Unit, integration, and regression tests.
- Structured observability without leaking secrets.
- Reproducible experiments and documented baselines.
- Migration and rollback strategy for persistent data.

## Progress policy

A milestone can be marked complete only when its implementation works, public interfaces are documented, automated tests pass, acceptance criteria are evidenced, known limitations are documented, and a clean environment can reproduce the result. Research-dependent milestones cannot be marked complete merely because a prototype exists.
