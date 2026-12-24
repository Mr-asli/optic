# OPTIC 0.5.0 Validation Report

## Scope and baseline

This release is built from the user-supplied OPTIC 0.4.0 archive (`optic-main.zip`). The source archive was retained separately and was not modified. The release working copy advances the package version to 0.5.0 and adds the scientific knowledge, discovery, bounded scientific-domain, cognition, controlled-improvement, provider, and research-source foundations documented in this repository.

## Automated results

Validation performed in the available Linux environment with Python 3.13.5:

- `python -m pytest -q`: **135 passed, 1 skipped**.
- The skipped test is the opt-in live Ollama integration test. It requires `OPTIC_TEST_OLLAMA_URL` and a running Ollama service; neither was available in this environment.
- `python -m compileall -q src tests`: passed.
- `python -m pip wheel . --no-deps --no-build-isolation --wheel-dir /tmp/optic-wheel`: built `optic_research_monitor-0.5.0-py3-none-any.whl` successfully.
- Installed the wheel into a fresh virtual environment with no dependencies: passed.
- Imported `optic_core`, `optic_research_agent`, `optic_research_common`, and `optic_research_monitor` from the installed wheel: passed; package versions reported `0.5.0`.
- Installed console entry points `optic-research --help` and `optic-research-agent --help`: passed.
- `python -m optic_research_monitor --help`: passed.
- `optic-research validate examples/research.json`: passed; 3 records, schema v1.
- `pip check` in the clean installed environment: no broken requirements.

Ruff, Mypy, and pip-audit were not installed in the available environment and were not run. The corresponding CI workflow installs and runs Ruff. A live Ollama request and live external bibliographic API calls were not verified in this environment. Python 3.11/3.12, Windows, macOS, and Android/Termux were not independently exercised here.

## Verified implementation scope

- Native, non-streaming Ollama `/api/chat` adapter with bounded request/response sizes, endpoint policy, response validation, model listing for local instances, health check, and normalized errors.
- SQLite-default runtime memory with a non-destructive JSON import path and preserved JSON-store compatibility.
- Typed scientific knowledge records with provenance, versioning, payload digests, relational links, optimistic concurrency, and explicit evidence-gated status transitions.
- Eight-stage discovery pipeline. It ingests and organizes supplied records, identifies open questions, performs bounded candidate reformulation, validates expression syntax without executing expressions, records experiment designs/results, and reports gaps. It does not execute scientific experiments or independently establish truth.
- Bounded numerical/computational foundations across neuroscience measures, fundamental physics, mathematics, electromagnetism, molecular biology, and complexity. These are not comprehensive scientific simulators.
- Deterministic cognition primitives for perception, world facts and conflict retention, rule-based reasoning, planning, heuristic metacognition, feedback logging, abstraction, and allow-listed operators.
- Evidence-gated constructive improvement evaluation with baseline comparison, generalization, robustness, security, compatibility, test gates, human-approved capability promotion, version history, and rollback references. Candidate code is not executed or deployed by this workflow.
- Shared read-only bibliographic transport for Crossref, OpenAlex, and Semantic Scholar. Research Agent and Research Monitor retain separate responsibilities, persistence, workflows, and CLIs.
- Research Monitor change tracking for new, updated, and unchanged items with persistent SQLite history.

## Known limitations and interpretation

- The Ollama adapter protocol and error paths are covered by deterministic tests, but no particular local model or live Ollama deployment is certified by this report.
- Bibliographic integrations are source adapters; live service availability, API quotas, and credentials depend on the deployment environment.
- Research Agent evidence assessment and discovery hypothesis reformulation remain bounded heuristics, not validated scientific reasoning or systematic-review automation.
- The six domain modules provide selected calculations and typed foundations only; they do not represent complete theories, full-scale simulators, or new scientific discoveries.
- Cognition components are inspectable engineering primitives, not evidence of human-like cognition, AGI, or ASI.
- Candidate self-improvement remains an evaluation and governance workflow; automatic source-code modification, execution of untrusted candidates, and production deployment are deliberately out of scope.
- No production-readiness or security-certification claim is made.

## Reproduction

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
python -m compileall -q src tests
optic-research validate examples/research.json
python -m pip wheel . --no-deps --no-build-isolation --wheel-dir dist
```

For live Ollama integration, install and start Ollama, ensure the selected model is available, set `OPTIC_TEST_OLLAMA_URL`, and run the opt-in integration test explicitly.
