# Changelog

All notable changes are documented here. OPTIC is an early-stage research and engineering project; compatibility changes are documented explicitly.

## 0.4.0 — Memory hardening and independent research agent

- Added a transactional SQLite memory store with WAL, schema validation, bounded persistence, integrity checks, and cross-process atomic consolidation while retaining the JSON store.
- Added hybrid retrieval using a host-injected embedding backend plus deterministic lexical ranking; no model downloads or provider lock-in.
- Hardened Wake memory concurrency, tool argument validation, and bounded agent failure handling and action parsing.
- Added a standalone `optic_research_agent` package with its own contracts, read-only arXiv source, project-question research planning, evidence assessment, SQLite persistence, and human review workflow.
- Added CLI commands for research runs, listing, and review; the research agent has no import dependency on `optic_core` and cannot modify source code or execute downloaded content.
- Added regression tests for transactional rollback, deduplication, hybrid retrieval, tool bounds, agent failures, research persistence, review preservation, and source parsing.
- M0/M1 implementation files and the approved branding assets remain unchanged.

## 0.3.0 — Provider interoperability and bounded cognitive integration

- Added an optional OpenAI-compatible Chat Completions adapter using only the Python standard library, with HTTPS policy, bounded timeouts/responses, normalized errors, and secret-safe behavior.
- Added deterministic bounded lexical memory retrieval with explainable matched terms; it is explicitly not semantic/embedding retrieval.
- Added an allow-listed tool registry with explicit approval gates and output limits.
- Added an experimental bounded plan/act/observe loop integrating a model adapter, optional memory retrieval, and host-registered tools.
- Added tests for provider response handling, transport limits, retrieval determinism, approval gates, and unknown-tool rejection.
- Expanded architecture and provider adapter documentation.
- Preserved the approved 3D master logo and its established derivatives unchanged.

## 0.2.0 — Engineering foundation expansion

- Added provider-neutral cognitive contracts, mock adapter, and synchronous orchestrator baseline.
- Added bounded Wake memory, atomic JSON Consolidation, and candidate-only Dreaming proposals.
- Hardened arXiv XML parsing, URL validation, snapshot validation, and atomic snapshot writes.
- Added a Crossref metadata adapter, optional deduplicated GitHub Issue notifications, and a scheduled GitHub Actions workflow.
- Added CI across Python 3.11–3.13, expanded tests, architecture decisions, threat model, operations, and brand guidance.

## 0.1.0

- Initial standalone Research Monitor, arXiv metadata retrieval, keyword triage, JSON snapshots, and offline dashboard.
