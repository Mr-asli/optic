# OPTIC 0.5.1 — File-by-File Classification Register

This register classifies every file in the release tree. `PRESERVE`, `IMPROVE`, `REFACTOR`, `MERGE`, `REPLACE`, and `REMOVE` are used as requested. A file with unchanged bytes from 0.5.0 is marked `PRESERVE`; changed files receive a reason that describes their disposition. No merge was performed.

## Final release files

Final inventory at register generation: **173 files** across **38 non-root directories**.

Classification totals: **PRESERVE 128 · IMPROVE 23 · REFACTOR 10 · MERGE 0 · REPLACE 12 · REMOVE 1**.

| File path | Classification | Decision / reason |
|---|---|---|
| `.editorconfig` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `.env.example` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `.gitattributes` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `.github/ISSUE_TEMPLATE/bug_report.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `.github/ISSUE_TEMPLATE/config.yml` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `.github/ISSUE_TEMPLATE/feature_request.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `.github/ISSUE_TEMPLATE/research_signal.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `.github/dependabot.yml` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `.github/pull_request_template.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `.github/workflows/ci.yml` | **IMPROVE** | Release documentation, validation evidence, or version/configuration metadata updated for 0.5.1. |
| `.github/workflows/codeql.yml` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `.github/workflows/research-monitor.yml` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `.gitignore` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `APPLYING-CHANGES.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `CHANGELOG.md` | **IMPROVE** | Release documentation, validation evidence, or version/configuration metadata updated for 0.5.1. |
| `CODE_OF_CONDUCT.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `CONTRIBUTING.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `LICENSE` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `MANIFEST.in` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `Makefile` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `README.md` | **IMPROVE** | Release documentation, validation evidence, or version/configuration metadata updated for 0.5.1. |
| `ROADMAP.md` | **IMPROVE** | Release documentation, validation evidence, or version/configuration metadata updated for 0.5.1. |
| `SECURITY.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `assets/banner.svg` | **REPLACE** | Reference-derived brand asset or wrapper; retains the approved mark geometry. |
| `assets/branding/README.md` | **REPLACE** | Reference-derived brand asset or wrapper; retains the approved mark geometry. |
| `assets/branding/optic-banner.png` | **REPLACE** | Reference-derived brand asset or wrapper; retains the approved mark geometry. |
| `assets/branding/optic-logo-3d.webp` | **REPLACE** | Reference-derived brand asset or wrapper; retains the approved mark geometry. |
| `assets/branding/optic-mark-512.png` | **REPLACE** | Reference-derived brand asset or wrapper; retains the approved mark geometry. |
| `assets/branding/optic-mark-64.png` | **REPLACE** | Reference-derived brand asset or wrapper; retains the approved mark geometry. |
| `assets/branding/optic-mark.webp` | **REPLACE** | Reference-derived brand asset or wrapper; retains the approved mark geometry. |
| `assets/branding/optic-social-preview.png` | **REPLACE** | Reference-derived brand asset or wrapper; retains the approved mark geometry. |
| `assets/favicon.svg` | **REPLACE** | Reference-derived brand asset or wrapper; retains the approved mark geometry. |
| `assets/logo.svg` | **REPLACE** | Reference-derived brand asset or wrapper; retains the approved mark geometry. |
| `assets/optic-architecture.svg` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `assets/optic-icon.svg` | **REPLACE** | Reference-derived brand asset or wrapper; retains the approved mark geometry. |
| `assets/optic-mark.png` | **REPLACE** | Reference-derived brand asset or wrapper; retains the approved mark geometry. |
| `assets/research-monitor-preview.svg` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `config/research.toml` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/architecture/CONTRACTS.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/architecture/M3-EXPERIMENT.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/architecture/OVERVIEW.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/architecture/PROVIDER-ADAPTER.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/audit/FILE-CLASSIFICATION-0.5.1.md` | **IMPROVE** | Release documentation, validation evidence, or version/configuration metadata updated for 0.5.1. |
| `docs/audit/SECOND-PASS-AUDIT-0.5.1.md` | **IMPROVE** | Release documentation, validation evidence, or version/configuration metadata updated for 0.5.1. |
| `docs/cognition/BASELINE.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/decisions/0001-abstraction-first-boundaries.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/decisions/0002-three-state-memory-boundary.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/decisions/0003-research-monitor-isolation.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/decisions/ADR-0005-scientific-knowledge-and-research-transport.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/development/RELEASE.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/development/TESTING.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/development/VALIDATION-REPORT-0.4.0.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/development/VALIDATION-REPORT-0.5.0.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/development/VALIDATION-REPORT-0.5.1.md` | **IMPROVE** | Release documentation, validation evidence, or version/configuration metadata updated for 0.5.1. |
| `docs/development/VALIDATION-REPORT.md` | **IMPROVE** | Release documentation, validation evidence, or version/configuration metadata updated for 0.5.1. |
| `docs/discovery/PIPELINE.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/improvement/WORKFLOW.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/knowledge/SCHEMA.md` | **IMPROVE** | Release documentation, validation evidence, or version/configuration metadata updated for 0.5.1. |
| `docs/providers/OLLAMA.md` | **IMPROVE** | Release documentation, validation evidence, or version/configuration metadata updated for 0.5.1. |
| `docs/research-agent/USAGE.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/research-monitor/ARCHITECTURE.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/research-monitor/OPERATIONS.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/research-monitor/USAGE.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/science/DOMAINS.md` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `docs/security/THREAT_MODEL.md` | **IMPROVE** | Release documentation, validation evidence, or version/configuration metadata updated for 0.5.1. |
| `examples/bounded_agent.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `examples/index.html` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `examples/research-agent-profile.json` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `examples/research.json` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `pyproject.toml` | **IMPROVE** | Release documentation, validation evidence, or version/configuration metadata updated for 0.5.1. |
| `src/optic_core/__init__.py` | **IMPROVE** | Public module/package version or user-agent metadata synchronized for the 0.5.1 patch. |
| `src/optic_core/adapters/__init__.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/adapters/base.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/adapters/mock.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/adapters/ollama.py` | **IMPROVE** | Public module/package version or user-agent metadata synchronized for the 0.5.1 patch. |
| `src/optic_core/adapters/openai_compatible.py` | **IMPROVE** | Public module/package version or user-agent metadata synchronized for the 0.5.1 patch. |
| `src/optic_core/agent.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/cognition/__init__.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/cognition/abstraction.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/cognition/engine.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/cognition/learning.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/cognition/metacognition.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/cognition/operators.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/cognition/perception.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/cognition/planning.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/cognition/reasoning.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/cognition/world_model.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/config.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/contracts.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/discovery/__init__.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/discovery/models.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/discovery/pipeline.py` | **REFACTOR** | Corrective implementation change to contracts, persistence, provenance, or a trust boundary. |
| `src/optic_core/errors.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/evaluation.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/improvement/__init__.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/improvement/evaluation.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/improvement/models.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/improvement/workflow.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/knowledge/__init__.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/knowledge/models.py` | **REFACTOR** | Corrective implementation change to contracts, persistence, provenance, or a trust boundary. |
| `src/optic_core/knowledge/sqlite_store.py` | **REFACTOR** | Corrective implementation change to contracts, persistence, provenance, or a trust boundary. |
| `src/optic_core/memory/__init__.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/memory/consolidation.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/memory/dreaming.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/memory/migrations.py` | **REFACTOR** | Corrective implementation change to contracts, persistence, provenance, or a trust boundary. |
| `src/optic_core/memory/retrieval.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/memory/sqlite_store.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/memory/wake.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/observability.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/py.typed` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/runtime/__init__.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/runtime/factory.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/runtime/journal.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/runtime/orchestrator.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/science/__init__.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/science/domains/__init__.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/science/domains/complexity.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/science/domains/electromagnetism.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/science/domains/fundamental_physics.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/science/domains/mathematics.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/science/domains/molecular_biology.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/science/domains/neuroscience.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/science/units.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_core/tools.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_agent/__init__.py` | **IMPROVE** | Public module/package version or user-agent metadata synchronized for the 0.5.1 patch. |
| `src/optic_research_agent/arxiv.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_agent/cli.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_agent/engine.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_agent/models.py` | **REFACTOR** | Corrective implementation change to contracts, persistence, provenance, or a trust boundary. |
| `src/optic_research_agent/sources.py` | **REFACTOR** | Corrective implementation change to contracts, persistence, provenance, or a trust boundary. |
| `src/optic_research_agent/store.py` | **REFACTOR** | Corrective implementation change to contracts, persistence, provenance, or a trust boundary. |
| `src/optic_research_common/__init__.py` | **IMPROVE** | Public module/package version or user-agent metadata synchronized for the 0.5.1 patch. |
| `src/optic_research_common/http.py` | **REFACTOR** | Corrective implementation change to contracts, persistence, provenance, or a trust boundary. |
| `src/optic_research_common/models.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_common/sources.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_monitor/__init__.py` | **IMPROVE** | Public module/package version or user-agent metadata synchronized for the 0.5.1 patch. |
| `src/optic_research_monitor/__main__.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_monitor/arxiv.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_monitor/cli.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_monitor/constants.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_monitor/dashboard.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_monitor/errors.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_monitor/github.py` | **REFACTOR** | Corrective implementation change to contracts, persistence, provenance, or a trust boundary. |
| `src/optic_research_monitor/models.py` | **REFACTOR** | Corrective implementation change to contracts, persistence, provenance, or a trust boundary. |
| `src/optic_research_monitor/sources/__init__.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_monitor/sources/arxiv.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_monitor/sources/base.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_monitor/sources/crossref.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_monitor/sources/openalex.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_monitor/sources/semantic_scholar.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_monitor/storage.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `src/optic_research_monitor/tracking.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/integration/test_ollama_live.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_advanced_foundations.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_arxiv.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_cognition.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_core_config.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_core_contracts.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_core_memory.py` | **IMPROVE** | Regression coverage added or expanded for a confirmed defect. |
| `tests/test_core_runtime.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_crossref.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_discovery.py` | **IMPROVE** | Regression coverage added or expanded for a confirmed defect. |
| `tests/test_github_publisher.py` | **IMPROVE** | Regression coverage added or expanded for a confirmed defect. |
| `tests/test_improvement.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_knowledge.py` | **IMPROVE** | Regression coverage added or expanded for a confirmed defect. |
| `tests/test_m2_m3_research_agent.py` | **IMPROVE** | Regression coverage added or expanded for a confirmed defect. |
| `tests/test_observability_evaluation.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_ollama_adapter.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_research_common.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_research_monitor_tracking.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_science_domains.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_source_config.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |
| `tests/test_storage_dashboard.py` | **PRESERVE** | Preserved unchanged from the 0.5.0 project tree. |

## Removed from the 0.5.0 path set

| Former path | Classification | Reason and replacement |
|---|---|---|
| `assets/branding/optic-logo-3d.png` | **REMOVE** | The image bytes are WebP, not PNG. Replaced with `assets/branding/optic-logo-3d.webp` without changing the source bytes; all internal references updated. |

## Merge disposition

No file was merged or consolidated in this patch. The Research Agent and Research Monitor were deliberately kept separate; only their pre-existing common transport infrastructure remains shared.

## Directory inventory

- `.github/`
- `.github/ISSUE_TEMPLATE/`
- `.github/workflows/`
- `assets/`
- `assets/branding/`
- `config/`
- `docs/`
- `docs/architecture/`
- `docs/audit/`
- `docs/cognition/`
- `docs/decisions/`
- `docs/development/`
- `docs/discovery/`
- `docs/improvement/`
- `docs/knowledge/`
- `docs/providers/`
- `docs/research-agent/`
- `docs/research-monitor/`
- `docs/science/`
- `docs/security/`
- `examples/`
- `src/`
- `src/optic_core/`
- `src/optic_core/adapters/`
- `src/optic_core/cognition/`
- `src/optic_core/discovery/`
- `src/optic_core/improvement/`
- `src/optic_core/knowledge/`
- `src/optic_core/memory/`
- `src/optic_core/runtime/`
- `src/optic_core/science/`
- `src/optic_core/science/domains/`
- `src/optic_research_agent/`
- `src/optic_research_common/`
- `src/optic_research_monitor/`
- `src/optic_research_monitor/sources/`
- `tests/`
- `tests/integration/`
