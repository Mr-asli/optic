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

**Current status: Expanded prototype; live provider qualification remains deployment-dependent.**

Deliverables: deeply immutable JSON-compatible contracts; provider-neutral lifecycle; deterministic mock adapter; OpenAI-compatible Chat Completions adapter; native Ollama `/api/chat` adapter with model listing, bounded requests/responses, normalized errors, usage metadata and explicit endpoint policy.

Acceptance: credential-free mock execution; provider-neutral contracts; bounded context and response; adapter error isolation; mocked protocol tests; conditional live-provider tests in environments where the service is available.

Not yet implemented: streaming, durable cancellation across provider calls, token-aware budgeting for all models, and universal provider capability negotiation. Retries are intentionally not automatic for model calls because request idempotency is not established. The 0.5.0 validation environment did not contain a running Ollama service; live model invocation is therefore not claimed as verified.

## M2 — Memory and orchestration foundations

**Current status: Expanded engineering baseline; semantic quality and long-running adaptation remain research-dependent.**

Implemented: bounded thread-safe Wake memory; atomic versioned JSON persistence for backward compatibility; SQLite as the runtime default; transactional SQLite persistence with WAL, full synchronous durability, schema checks, bounded records, integrity checks and non-destructive checksum-tracked JSON import; deterministic ID/content deduplication with provenance; candidate-only tag-overlap Dreaming; lexical retrieval; and an injected-embedder hybrid retrieval interface with normalized lexical/semantic score components. Record metadata is recursively frozen and JSON-validated.

Safety boundaries: no embedding model is downloaded or selected implicitly; vector generation is injected by the host. Embeddings are not persisted or incrementally indexed by the core. JSON remains an explicit compatibility backend. Legacy source files are preserved after migration.

Remaining work: empirical embedding model selection, durable vector-index lifecycle, calibrated relevance, semantic contradiction detection, human-reviewed memory correction, long-term forgetting/retention policy and multi-process stress testing across operating systems. These are not claimed complete without evidence.

## M3 — Integrated cognitive processes

**Current status: Deterministic cognition primitives and a bounded synchronous agent runtime are implemented; a complete autonomous cognitive architecture is not.**

Implemented: bounded plan/act/observe loop; strict JSON action validation; host-registered tool allow-list; approval gate; argument/output/context limits; memory retrieval injection; adapter/tool failure handling; untrusted treatment of retrieved observations; and optional append-only SQLite audit journaling. New deterministic cognition primitives include observation normalization, provenance-aware world facts, contradiction retention, explicit rule-based inference, dependency-aware planning, heuristic evidence coverage, feedback logging, exact-feature abstraction, and registered numeric operators. These are composable engineering components, not human-like cognition.

Remaining work: durable run checkpoints, cancellation, enforceable per-tool process isolation/timeouts, idempotency contracts, recovery after ambiguous external side effects, multimodal perception, calibrated world-model updates, learned reasoning, multi-agent coordination, long-horizon planning, and benchmarked gains over baselines. Python cannot safely terminate arbitrary in-process tool handlers; timeout claims are intentionally not made. M3 acceptance still requires reproducible comparative evaluation and documented failure cases.

## Independent Research & Development Agent

**Current status: Standalone research workflow implemented; scientific reasoning quality remains unvalidated.**

The separate `optic_research_agent` package owns its own contracts, project profile, source protocol, arXiv read-only adapter, SQLite evidence store, relevance assessment pipeline, query planning from project research questions, cycle execution, and human review states. It does not import or require `optic_core`, does not modify project files, and cannot execute retrieved code. Optional analyst implementations can be injected without binding the agent to a specific model provider. Its built-in baseline uses transparent lexical overlap and explicitly low confidence; this is triage, not semantic scientific judgment.

## M4 — Adaptive cognition and controlled improvement

**Current status: Evidence-gated capability improvement workflow implemented; automatic self-modifying runtime remains research-dependent.**

Implemented in 0.5.0: typed Problem → Structure → Operator → Experiment → Capability artifacts; baseline/candidate metric comparison; minimum repetitions and sample counts; generalization and robustness thresholds; failure, security, compatibility and test gates; human-approved capability promotion; append-only version history and explicit rollback references.

The workflow evaluates externally produced candidate artifacts and recorded benchmark evidence. It does not execute untrusted generated source code, rewrite production files, alter security policy or automatically promote model output. Durable learning, adaptive model weights, autonomous patch generation and longitudinal adaptation remain unimplemented.

Research questions: Which feedback signals support robust adaptation? How can changes to persistent state remain traceable, reversible and safe? How should longitudinal regressions and distribution shifts be detected?

## M5 — Scientific foundations and generality evaluation

**Current status: Foundational domain calculations and an evidence-aware discovery workflow implemented; comprehensive scientific modeling and generality evaluation remain incomplete.**

Implemented in 0.5.0: typed knowledge records and evidence-linked status transitions; an eight-stage provenance-aware discovery workflow; safe scalar mathematical expression validation; tested numerical foundations across neuroscience data measures, fundamental physics, mathematics, electromagnetism, molecular biology and complexity; and a controlled improvement evaluation harness.

Not implemented: comprehensive domain simulators, validated cross-domain causal theories, autonomous full-text scientific understanding, experimental apparatus control, broad transfer or long-horizon intelligence benchmarks. Work in each domain must remain scoped to explicit mathematical assumptions, units, validity conditions and independent evidence.

No benchmark score or feature list alone establishes AGI. Claims require broad, independently reproducible evidence and explicit limitations.

## OPTIC 0.6.0 — Core provenance hardening and Open Frontier baseline

The 0.6.0 release adds a transactional scientific-knowledge schema 2 → 3 migration, commit-audit metadata and version-pinned Evidence provenance; strengthens hybrid-memory input and numeric handling; improves selected scientific calculator stability; exposes the Research Agent's bounded agenda cycle; and creates a GitHub-native Open Frontier participation baseline with four contribution gateways. Research Agent and Research Monitor remain separate, and Open Frontier does not duplicate Core scientific storage.

The release does **not** make the broader scientific or cognitive research milestones complete. Hypothesis status semantics, calibrated evidence quality, machine-readable experimental datasets, persistent cross-run hosted research archives, public Core↔Frontier exchange contracts and durable capability-registry storage remain open. GitHub Discussions categories require repository settings and were not enabled by this source archive. Hosted CI and live provider execution must be verified after the ZIP is applied to GitHub.

## OPTIC 0.5.1 — Independent audit and corrective patch

The 0.5.1 patch adds append-only scientific record-version snapshots, append-only Research Agent review events, immutable evidence/experiment/result identities, bounded Monitor input records, safer GitHub redirect handling, recursively immutable Agent provider metadata, and corrected reference-derived branding. It does not claim to resolve the broader research-dependent milestones or the live-service verification limits documented in the audit report.

## OPTIC 0.5.0 — Implemented engineering expansion

The 0.5.0 release adds a native Ollama adapter; SQLite-default runtime and non-destructive JSON memory migration; deeply frozen record metadata; scientific knowledge storage with explicit provenance and evidence-gated transitions; shared read-only bibliographic transport for OpenAlex, Semantic Scholar and Crossref; Monitor-side SQLite change tracking; eight-stage discovery reporting; bounded foundations for six scientific domains; deterministic cognition components; and evidence-gated capability improvement with human approval and rollback references.

Research Agent and Research Monitor remain separate packages and workflows. `optic_research_common` contains only normalized source records and bounded HTTP transport. Live external-provider and local Ollama availability is deployment-dependent; the current automated suite verifies deterministic protocol behavior and failures but does not assert universal network access.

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
