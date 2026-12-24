# Changelog

## [0.5.2] - 2026-12-24

### Fixed
- Normalized the root-level 1024 × 1024 project icon to the exact crop and proportions of the approved 512 × 512 emblem master.
- Re-encoded the 512 × 512 WebP icon as lossless WebP so its decoded pixels match the PNG master exactly.
- Updated branding documentation and release metadata to describe the verified asset relationships accurately.

### Validation
- The full logo image decodes to pixels identical to the supplied reference image.
- The SVG logo, icon and favicon reference the same 512 × 512 emblem master; favicon rendering was inspected at 16, 32, 48 and 64 pixels.
- Full project tests, compilation, package build/install, CLI checks, SVG/Markdown/JSON validation and clean ZIP extraction are recorded in `docs/development/FINAL-WHOLE-PROJECT-REVIEW-0.5.2.md`.

## [0.5.1] - 2026-12-24

### Fixed
- Fixed a missing `dataclasses.replace` import in discovery metadata preservation and added a regression test.
- Made Research Agent item metadata recursively immutable, detached caller-owned containers, preserved shared-provider categories/DOI/update metadata, and serialized frozen metadata safely.
- Prevented the GitHub Issue publisher from following redirects with a bearer token; restricted its transport to the official HTTPS API origin and bounded payload/token inputs.
- Made scientific evidence, experiment designs and experiment results immutable under existing record IDs so provenance cannot be silently rewritten.
- Added append-only scientific knowledge record-version history and a transactional, non-destructive schema 1 → 2 migration. Existing current records are backfilled as a single baseline snapshot; older snapshots that were never stored cannot be recovered.
- Added append-only Research Agent human-review events with reviewer, rationale, timestamps and status transitions; added a non-destructive schema 1 → 2 migration.
- Added field-size and collection-count bounds for untrusted Research Monitor records.
- Refused JSON-memory migration when source and SQLite destination resolve to the same file.
- Corrected `record_from_dict` so it does not mutate caller-owned mappings.
- Replaced approximate SVG brand paths with source-derived assets: the primary logo is byte-identical to the supplied reference image, and standalone icon variants are crops of the exact emblem geometry.
- Removed generated caches and packaging metadata from release contents.

### Changed
- Bumped package and public module versions to 0.5.1 and synchronized CI release metadata checks.
- Updated schema, branding, security and audit documentation to describe actual persistence and review behavior.
- Added an independent second-pass audit report, complete file-by-file classification register, and reproducible validation report.

### Validation notes
- Local test suite and deterministic protocol tests are recorded in `docs/development/VALIDATION-REPORT-0.5.1.md`.
- A live Ollama deployment, external provider availability, and unavailable static-analysis tools remain unverified where the release environment does not provide those services/tools.

All notable changes are documented here. OPTIC is an early-stage research and engineering project; compatibility changes are documented explicitly.

## [0.5.0] - 2026-12-24

### Added
- Native Ollama `/api/chat` provider adapter with bounded request/response sizes, endpoint policy, model listing, health checks and normalized provider errors.
- SQLite as the runtime default and a checksum-tracked, non-destructive JSON-memory import path.
- Recursively frozen metadata at core and scientific knowledge boundaries.
- Typed scientific knowledge records and a SQLite knowledge store with versions, payload integrity, relational links, optimistic concurrency and explicit evidence-gated epistemic status transitions.
- Eight-stage scientific discovery pipeline with auditable reports, conservative candidate reformulation, safe mathematical expression validation and experiment-result integration.
- Tested numerical foundations for neuroscience measures, fundamental physics, mathematics, electromagnetism, molecular biology and complexity.
- Deterministic cognition primitives for perception, world facts, conflict retention, rule-based reasoning, planning, heuristic metacognition, feedback logging, abstraction and allow-listed operators.
- Evidence-gated constructive improvement workflow with baseline comparison, generalization/robustness/security/compatibility/test gates, human-approved capability versioning and rollback references.
- `optic_research_common` for shared HTTPS-bounded Crossref, OpenAlex and Semantic Scholar metadata transport, without merging Agent and Monitor workflows.
- Research Monitor SQLite change tracking with new/updated/unchanged detection and separate read-only discovery / Issue-publishing CI jobs.
- Updated chrome/blue spiral-eye identity and high-resolution banner, social preview and icon assets.
- Architecture, knowledge, discovery, science, cognition, improvement, provider, security and operations documentation.

### Changed
- Bumped the project release version to 0.5.0.
- Kept Research Agent and Research Monitor independent while sharing read-only metadata transport and normalized records.
- Updated README, roadmap, workflows and examples to match implemented 0.5.0 behavior and explicit limitations.

### Security and limitations
- No AGI/ASI or human-like cognition claim is made.
- Research sources and model outputs remain untrusted data; external research code is never executed.
- Candidate self-improvement artifacts are not executed or deployed automatically.
- Live Ollama invocation and live external API reachability were not tested in the local build environment; deployment checks remain required.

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
