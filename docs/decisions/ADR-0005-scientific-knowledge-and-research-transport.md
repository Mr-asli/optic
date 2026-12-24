# ADR-0005: Scientific Knowledge Store and Shared Read-Only Research Transport

- **Status:** Accepted
- **Date:** 2026-12-24
- **Decision scope:** OPTIC 0.5.0

## Context

OPTIC needed a typed scientific knowledge model that distinguishes sources, documents, claims, evidence, hypotheses, experimental designs/results, scientific models, relationships and research questions. Separately, Research Agent and Research Monitor needed overlapping bibliographic retrieval from Crossref, OpenAlex and Semantic Scholar without merging their responsibilities or stores.

## Decisions

1. Add `optic_core.knowledge` as a SQLite-backed store separate from episodic memory. Store stable IDs, versions, timestamps, frozen JSON metadata, foreign-key links and payload digests.
2. Require optimistic concurrency for updates. Claim, hypothesis, model and relationship status changes use explicit review methods with provenance and evidence gates; direct record construction cannot silently promote epistemic status.
3. Add an eight-stage deterministic discovery orchestration layer. Candidate generation is conservative and inspectable; mathematical expressions use a restricted AST grammar. The pipeline does not execute experiments or source material.
4. Add `optic_research_common` to share fixed-host, bounded HTTP transport and normalized bibliography records only. Research Agent and Research Monitor retain separate CLI commands, relevance policy, stores, outputs and side-effect boundaries.
5. Keep Monitor change tracking in its own SQLite database. In CI, discovery has read-only permission and notifications are published by a separate dependent job with Issue-write permission.
6. Add domain-specific, deterministic calculation primitives, a deterministic cognitive baseline and an evidence-gated capability improvement workflow, each with explicit scope limits.

## Alternatives considered

- **One graph database for all data:** rejected for 0.5.0. Required relationships can be represented with relational foreign keys and indexed record/link tables. A graph store would add operational complexity without a demonstrated traversal workload.
- **Merge Agent and Monitor:** rejected because their goals, state lifecycles and side effects differ. Share only the transport/model contract.
- **Store scientific claims in episodic memory:** rejected because conversational/working memory semantics are not equivalent to source-grounded evidence, hypothesis lifecycle or experiment result provenance.
- **Auto-promote model-generated findings:** rejected. Candidate hypotheses and relationships remain explicitly provisional until evidence gates and human review.
- **Automatically execute candidate code during improvement:** rejected for this baseline. Candidate execution and production source modification require separately designed sandboxing, capability isolation, resource limits and review.

## Consequences

The project gains testable, inspectable foundations and durable provenance. It does not gain automatic truth verification, full scientific discovery, full cognitive learning or general intelligence. Evidence quality and evaluator trust remain external review responsibilities. New SQLite stores require explicit, versioned migrations for future schema changes.

## Validation

The release validation report records automated tests, package builds, static checks and deployment-dependent integrations. Live external API availability and a running Ollama server were not available during the local build; no live provider success is claimed.
