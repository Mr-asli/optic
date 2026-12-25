# Changelog

## [0.6.5] - 2026-12-25 (validation candidate)

### Security and ingestion
- Replaced default `urlopen` behavior in the independent Research Agent and Research Monitor arXiv adapters with dedicated openers whose redirect handler refuses 301, 302, 307, and 308 responses. Requests fail closed rather than following a changed destination.
- Validated Atom `<id>` values at each adapter boundary: only HTTP(S) URLs on the exact `arxiv.org` hostname, default scheme ports, no credentials/query/fragment/percent escapes, and supported legacy or modern arXiv identifier syntax are accepted. Invalid entries are skipped; generic public ResearchItem contracts remain unchanged.
- Replaced Monitor `_clean_id` URL splitting with strict URL parsing and corrected version removal to strip only a terminal `vN` suffix. Legacy IDs and versioned IDs remain intact in stored item IDs.
- Restricted alternate links to HTTPS `arxiv.org` URLs for the same base paper ID.
- Preserved the 5 MB response cap, UTF-8 validation, and DTD/entity rejection. Added a stdlib Expat structural preflight that rejects XML deeper than 64 levels or containing more than 50,000 elements before ElementTree tree construction. The initial XML hardening stage added no XML dependency. A subsequent security follow-up adopted `defusedxml>=0.7.1,<0.8` for final parsing, retaining the Expat structural preflight and existing response limits. The selected and tested version is `defusedxml==0.7.1`. No Bandit finding was silenced.
- Hardened Research Agent URL canonicalization to reject raw leading, trailing, and embedded whitespace plus Unicode control characters before URL parsing. Raw input is no longer silently stripped; percent-encoded path data such as `%20` remains accepted. Added regression coverage for whitespace, tab, newline, carriage return, NUL, DEL, and non-breaking space inputs.

### Memory and Knowledge Store scope
- Added one explicit runtime-validated `MemoryRecord` decoder shared by JSON loading and legacy JSON migration. It validates required/optional field types, preserves constructor defaults for omitted `created_at`, `tags`, and `metadata`, and rejects unknown keys before object construction. Input failures are surfaced as `PersistenceError`.
- Made the Knowledge Store write and status-transition helpers generic over a `KnowledgeRecord` subtype, preserving concrete return types without `type: ignore[return-value]`. Shadowed `list[...]` return annotations now use `builtins.list[...]`.
- Hardened Knowledge Store migration and recovery so an existing current-version snapshot must match the current record's kind, payload, and digest. Metadata-less recovery and schema-1 migration no longer silently ignore conflicting snapshots; schema-2 migration also rejects conflicting or missing current snapshots. Failures are raised as controlled persistence errors and migration data changes roll back transactionally.
- Added regression tests for conflicting metadata-less and schema-1 history snapshots, plus conflicting and missing schema-2 current snapshots. These changes preserve schema v3, public knowledge contracts, record APIs, and the existing status-transition model; they do not introduce a new schema migration.

### Tests and candidate status
- Added dedicated local-HTTP redirect tests for both adapters and each of 301/302/307/308. They verify the no-redirect handler, verify the opener installs it, and prove that the redirect destination receives no request.
- Added XML depth/element-count preflight tests and JSON/Migration parity tests for valid defaults, malformed fields, and unknown keys.
- Removed previously observed style and unused-code findings through targeted source edits; no broad or blind Ruff auto-fix was used. An earlier 490-pass run measured 93.36% line coverage; that coverage figure is historical and was not recalculated during the later 508-pass run.
- The latest full user-side validation on Android/Termux with CPython 3.13.13 reported 508 passed, 1 skipped, and 0 failed with warnings treated as errors. Ruff reported no findings, `ty` reported no diagnostics, and the source-only Bandit scan reported no findings. The skipped live Ollama integration requires `OPTIC_TEST_OLLAMA_URL`; no live Ollama invocation is claimed.
- Refreshed `RELEASE-MANIFEST-0.6.5-xml-security.sha256` after the migration and URL fixes. The manifest contains 224 unique payload-file entries; all 224 hashes were independently verified, with the manifest itself excluded from its own hash list.
- Final validation and static-analysis results are recorded in `docs/development/VALIDATION-REPORT-0.6.5.md`. This version remains a candidate and is not marked Stable.

## [0.6.4] - 2026-12-25

### Fixed
- Enforced one identity namespace across canonical memory record IDs and generated duplicate aliases. Canonical/alias collisions and aliases claimed by multiple canonical records now fail with `PersistenceError(code="IDENTITY_COLLISION")`.
- Replaced silent same-ID metadata loss with explicit `METADATA_CONFLICT` failures when source, creation timestamp, tags, or user metadata differ. Content identity conflicts are also rejected without overwriting stored records.
- Made alias replay compare the complete provenance payload (`source`, `created_at`, `tags`, and user metadata). Exact replay is idempotent; changed payloads fail with `PROVENANCE_CONFLICT`.
- Added structured persistence diagnostics (`code`, `record_id`, `field`, `previous`, `incoming`) while retaining the existing exception type.
- Reserved `duplicate_provenance` as an engine-maintained ledger within the existing metadata serialization for compatibility; it is excluded from user metadata comparisons and canonical replay checks.

### Compatibility and scope
- No SQLite schema or migration was added. Knowledge Store schema v3, public knowledge contracts, `HypothesisStatus`, Runtime, read paths, and Wake/Consolidation/Dreaming boundaries remain unchanged.
- MEM-04 remains documented as a design limitation: `content_digest` is a normalized semantic-content fingerprint, not a full-record integrity digest. No digest redesign is included.
- JSON and SQLite consolidation/import paths share the same merge policy. SQLite failures roll back within the existing transaction; JSON writes occur only after a complete successful merge.

### Tests and validation
- Added regression coverage for canonical/alias collisions in both orderings, duplicate alias ownership, canonical and alias metadata/tags/timestamp conflicts, idempotent replay, JSON/SQLite parity, structured diagnostics, and SQLite import rollback.
- Exact results and outstanding checks are recorded in `docs/development/VALIDATION-REPORT-0.6.4.md`.

## [0.6.3] - 2026-12-25

### Fixed
- Added integrity verification for SQLite memory records against their persisted SHA-256 content digests. Corrupted payloads now fail closed during load, merge, and legacy-import reads rather than being returned as trusted memory.
- Added fingerprint verification and payload-shape validation before Research Monitor change tracking compares a persisted item with a new observation. Corrupted historical payloads now abort the transaction instead of being silently classified as unchanged.
- Normalized malformed HTTP protocol failures (`http.client.HTTPException`) at scholarly, OpenAI-compatible, and Ollama transport boundaries.
- Corrected `SQLiteAgentJournal.list_events()` so its documented default read limit remains usable when a journal is configured with a smaller per-run event cap; also normalized non-string event types, publisher methods, and invalid knowledge/research status selectors to controlled validation errors.
- Closed provider input-validation gaps: OpenAI-compatible and Ollama endpoints now reject port zero and overlong base URLs; API keys reject control characters; Ollama and GitHub credentials reject unsafe control characters; arXiv Agent timeout conversion safely rejects extreme integers.
- Hardened shared scholarly HTTP headers against cookie/proxy-authorization injection, control characters, and case-insensitive duplicate custom names while preserving the documented OpenAlex bearer-token header.
- Normalized surrounding whitespace in OpenAI-compatible base URLs and retained safe reserved-header restrictions.

### Tests and coverage
- Added deterministic regression tests for the defects above and expanded tests across knowledge-store migrations/version pins, memory integrity, cognition, scientific domains, eight-stage discovery, constructive improvement, research-source adapters, Research Agent lifecycle/store/CLI, Monitor sources/dashboard/tracking, and publisher failure paths.
- The full source line-coverage run reports 94% overall. HTTP transport, OpenAI-compatible adapter, Ollama adapter, Monitor arXiv ingestion, and GitHub publisher each reach 100% line coverage in the measured test run.

### Compatibility and preservation
- No SQLite schema version, public knowledge-record contract, provider API contract, or existing CLI command shape was changed.
- No automatic data migration is introduced. Existing schema-3 Knowledge Store databases remain schema 3; memory and Monitor integrity checks use digest/fingerprint fields already persisted by prior versions.
- Existing Research Agent/Monitor separation, Wake/Consolidation/Dreaming boundaries, `HypothesisStatus`, configuration defaults, and scientific calculation algorithms are preserved.
- Historical audit reports and release manifests remain unchanged. Current release pointers and provider User-Agent strings target v0.6.3.

### Validation
- Exact test, coverage, compile, packaging, install, CLI, syntax/asset, link, and manifest results are recorded in `docs/development/VALIDATION-REPORT-0.6.3.md`.
- Ruff, Mypy, and pip-audit could not be run because those tools were not available and package-index access was unavailable. Live external services and hosted GitHub Actions remain outside local validation.

## [0.6.2] - 2026-12-25

### Fixed
- Made the shared scholarly HTTP transport reject falsey non-mapping header inputs instead of silently treating them as absent. Timeout values are converted safely before range checks, so extremely large integers produce a stable validation error rather than leaking `OverflowError`.
- Hardened the OpenAI-compatible adapter's optional headers: bounded mapping size and field lengths, RFC-token header names, control-character rejection, case-insensitive duplicate detection, and refusal of transport/authentication/content negotiation overrides.
- Validated OpenAI-compatible endpoint authorities and ports, and bounded API-key values before constructing a request.
- Applied the same overflow-safe timeout validation to the native Ollama adapter.

### Tests
- Added direct protocol tests for successful OpenAI-compatible responses, normalized malformed responses, safe custom headers, rejected header injection/overrides, invalid authorities and extreme timeout values.
- Added scholarly transport tests for falsey invalid header inputs, valid custom headers, transient retry behavior, response-size limits, unexpected JSON shapes and extreme timeout values.

### Documentation and release consistency
- Synchronized current release metadata, provider User-Agent strings, README, schema/provider guides, apply instructions and current validation pointer to v0.6.2. Historical release reports remain unchanged.
- Added a release-specific audit and validation report; no persisted database schema or existing public record contract was changed.

### Validation
- Full offline test, compile, wheel/install, CLI, configuration parsing, documentation-link and manifest checks are recorded in `docs/development/VALIDATION-REPORT-0.6.2.md`. Live external services and hosted CI are not represented as locally verified.

## [0.6.1] - 2026-12-25

### Fixed
- Closed SQLite connections explicitly in migration and persistence test fixtures. Python's SQLite connection context manager commits or rolls back transactions but does not close the connection; the previous fixtures could therefore emit delayed `ResourceWarning` messages during garbage collection.
- Restricted the shared scholarly HTTP transport to approved hosts on HTTPS port 443 and bounded/validated caller headers, including blocking transport-critical header overrides. Added regression tests for malformed ports and unsafe/oversized headers.
- Synchronized the distribution, import-package, provider User-Agent, and CI release metadata to `0.6.1`.
- Updated the current README release description and added a release-specific validation report while retaining historical 0.6.0 reports unchanged.

### Validation
- Full test suite, compile checks, clean wheel build/install, package/CLI smoke checks, workflow/config parsing, Markdown link checks, and release-manifest verification are recorded in `docs/development/VALIDATION-REPORT-0.6.1.md`.
- Live Ollama and external research-provider services remain opt-in and are not represented as locally verified.

## [0.6.0] - 2026-12-24

### Added
- Added schema 3 for the scientific knowledge store with append-only commit actor/reason metadata and a public `version_entries()` read API, while preserving the previous `version_history()` contract.
- Added evidence provenance pins for the exact Claim and Source versions committed with each new Evidence record; callers can additionally identify the exact Document version belonging to the Evidence source.
- Added four GitHub-native Open Frontier contribution forms, ready-to-publish anchor Issue drafts, and documentation for its charter, gateways, independent research/integration lifecycles, and Core/Frontier ownership boundaries.
- Exposed the existing Research Agent agenda-cycle workflow through a bounded `cycle` CLI and a read-only scheduled GitHub Actions workflow.

### Changed
- Bumped the distribution and all four import package versions to 0.6.0 without renaming the established distribution.
- Hardened hybrid memory result limits, embedding batch validation, vector dimensionality checks and cosine similarity for large finite values.
- Improved numerical stability of selected electrostatics and kinetic-energy calculations by scaling binary mantissas/exponents rather than relying on intermediate products or logarithmic approximations.
- Normalized natural-language arXiv queries while preserving explicit arXiv field/boolean expressions.
- Enforced a within-process three-second minimum gap between completed arXiv API requests and serialized source instances within one process.
- Pinned workflow Actions to verified full commit SHAs, disabled persisted checkout credentials, and revalidated Monitor snapshots after artifact download before Issue publishing.
- Escaped externally supplied Monitor metadata before rendering it into GitHub Issues to prevent HTML/Markdown injection and unintended mentions.
- Added a per-file SHA-256 release manifest and instructions for independent archive verification.

### Compatibility and migration
- Scientific Knowledge Store schema 2 migrates transactionally to schema 3. Existing record payloads, timestamps and digests are retained; actor/reason values that schema 2 never captured are marked unavailable rather than fabricated. Schema 1 retains only its current payload as a migration-time baseline because earlier snapshots did not exist.
- `HypothesisStatus` and its current review gates remain unchanged. The existing public `put()` call shape and `version_history()` return type remain compatible; audit metadata arguments and `version_entries()` are additive.
- Existing Research Agent `run`, `list`, and `review` commands remain; `cycle` is additive. Monitor/Agent stores and responsibilities remain independent.
- Open Frontier uses GitHub-native Issues, Discussions and pull requests. No second scientific database, separate repository, custom platform or Frontier Lab is introduced.

### Validation scope
- Release-specific validation, archive inventory, environment constraints and remaining unverified integrations are recorded in `docs/development/VALIDATION-REPORT-0.6.0.md`.
- The release does not claim AGI/ASI, universal scientific validation, or a zero-defect guarantee.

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
