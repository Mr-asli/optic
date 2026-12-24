# OPTIC Architecture Overview

## Purpose

This document describes the implemented 0.5.0 baseline and its trust boundaries. It distinguishes working, tested components from open research problems. OPTIC is an open engineering/research prototype, not a foundation model and not a claim that AGI has been achieved.

## System context

```text
                            Human / Researcher
                          review and authorization
                                    |
          +-------------------------+--------------------------+
          |                         |                          |
          v                         v                          v
     OPTIC Core               Research Agent            Research Monitor
          |                         |                          |
   +------+-------+           +-----+------+             +-----+------+
   | Runtime      |           | agenda     |             | schedule   |
   | memory       |           | assessment |             | snapshots |
   | knowledge    |           | own SQLite |             | change DB |
   | discovery    |           +------------+             | dashboard |
   | science      |                                      | Issues    |
   | cognition    |             shared read-only         +------------+
   | improvement  |<---------- source contracts ---------+------------+
   +--------------+             optic_research_common
```

Research Agent and Research Monitor are separate applications with separate processing pipelines, persistence, CLI operations and side-effect policies. `optic_research_common` shares only bounded HTTP transport and normalized bibliography records; it does not merge or schedule their workflows. Neither research package imports `optic_core`.

## Dependency rules

1. Core contracts remain provider-neutral and validate/freeze nested metadata.
2. Runtime depends on contracts and adapter/store abstractions, not a vendor SDK.
3. Provider adapters translate external API behavior at the boundary.
4. Wake is bounded working context; Consolidation owns explicit persistence; Dreaming emits unverified candidates.
5. Knowledge records retain source/document/evidence/result provenance and version history.
6. Discovery stages are explicit and cannot silently promote candidate hypotheses.
7. Science modules use explicit units and bounded formulas; they do not imply full domain simulation.
8. Cognition primitives expose deterministic behavior and heuristic status.
9. Improvement candidates require measurable evidence and human authorization before capability registry promotion.
10. Research Monitor and Research Agent share only read-only source transport/records; their task responsibilities remain independent.
11. GitHub notification publishing is isolated from read-only discovery and only creates Issues.

## Implemented modules

| Module | Current behavior | Known boundary |
|---|---|---|
| `optic_core.contracts` | Typed task/model/result/memory/proposal contracts; recursively frozen JSON metadata | Not a formal cognitive theory |
| `optic_core.config` | Validates runtime and provider settings including Ollama/OpenAI-compatible selection and SQLite/JSON backend choice | No `.env` auto-loading or secret manager |
| `optic_core.runtime` | Composition root for explicit provider and SQLite-default memory; one-time checksum-based JSON import | No resumable agent checkpoints or streaming |
| `optic_core.adapters.ollama` | Native non-streaming `/api/chat`, model listing, health check, bounded timeout/request/response handling | Live deployment availability and model-specific behavior remain deployment checks |
| `optic_core.memory` | Wake, Consolidation, Dreaming, JSON compatibility, SQLite/WAL, non-destructive migration and lexical/injected-hybrid retrieval | No bundled embeddings, vector persistence or semantic contradiction engine |
| `optic_core.knowledge` | Ten typed scientific record types, versioned SQLite, digest and foreign-key validation, explicit evidence-gated status transitions | Not truth verification or automated peer review |
| `optic_core.discovery` | Eight-stage workflow and structured stage reports; conservative question reformulation; safe expression grammar; experiment-result integration | Does not run experiments or provide free-form semantic scientific discovery |
| `optic_core.science` | SI-oriented units and bounded tested primitives across six domains | Not comprehensive simulators, solvers or domain theories |
| `optic_core.cognition` | Observation normalization, candidate world facts, conflict preservation, rule inference, planning, heuristic review, feedback ledger, exact-feature abstraction and allow-listed operators | Not learned or human-like cognition |
| `optic_core.improvement` | Evidence-gated candidate evaluation, human approval, versioned capability records and rollback pointer | Does not execute untrusted candidate code or rewrite production source |
| `optic_research_common` | HTTPS allow-listed metadata transport for Crossref, OpenAlex and Semantic Scholar with bounded retries/responses | Read-only bibliographic transport, not research policy |
| `optic_research_monitor` | arXiv/Crossref/OpenAlex/Semantic Scholar ingestion, transparent keyword triage, JSON/HTML snapshots, SQLite change history and optional Issue publishing | No scientific validation or full-text analysis |
| `optic_research_agent` | Own project profile/query agenda, candidate assessment, SQLite evidence store and human review across four sources | Does not import Monitor/Core, execute documents or mutate the project |
| `optic_core.evaluation` | Deterministic phrase-presence smoke checks | Not a general intelligence benchmark |

## Runtime lifecycle

`Orchestrator.execute(TaskRequest)` bounds prompt/context characters, builds a `ModelRequest`, invokes the configured adapter once and returns a terminal `TaskResult`. Adapter exception details are normalized at the boundary; credentials and provider response bodies are not returned as public error text. Automatic retries are intentionally absent for model generation requests because idempotency is not established.

`create_runtime()` selects the configured adapter only when `OPTIC_MODEL_PROVIDER` is explicit. With no provider it fails configuration rather than silently selecting a fake model. SQLite is the default memory backend; JSON remains an explicit compatibility backend. If the legacy JSON snapshot exists, a bounded, checksum-tracked import merges it into SQLite once and preserves the original file.

## Knowledge and discovery lifecycle

The knowledge store is separate from episodic memory. Source and Document records precede Claims and Evidence; ResearchQuestions precede Hypotheses; Experiments precede ExperimentResults. Relationship, ScientificModel and other status changes require explicit review methods with provenance checks. The discovery pipeline performs eight named stages and returns an audit report even when stages contain gaps.

The built-in hypothesis reformulator only handles a few explicit syntactic question patterns. Mathematical formalization validates syntax using a safe AST grammar; it does not prove a theorem or execute arbitrary expressions. The pipeline does not run experiments. Only actual, stored ExperimentResult records can influence tested/supported/contested/validated/rejected status.

## Persistence and compatibility

Runtime memory JSON and SQLite retain their existing schema contracts; new scientific knowledge and research-monitor tracking databases each have independent schema version metadata. SQLite stores use foreign keys, transactions, WAL, full synchronous durability, bounded records and integrity checks. Any schema change needs an explicit migration plan, compatibility tests, and rollback guidance.

## Future extension points

- Durable resumable agent checkpoints, cancellation and safe process isolation.
- Empirical embedding selection, vector-index persistence and calibrated retrieval.
- Deeper full-text scientific reconstruction and validated domain-specific hypothesis generation.
- Domain-specific solvers and independently validated computational models.
- Calibrated perception/world models, learned reasoning and transfer evaluation.
- Sandboxed, independently reviewed candidate execution and deployment workflows.

These are not claimed as implemented.
