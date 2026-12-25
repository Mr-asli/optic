# OPTIC v0.6.1 — Release Validation Report

## Scope and source identity

This is a maintenance release based on the supplied v0.6.0 archive. The input archive SHA-256 was:

```text
8c58497665bc02f0b96c2c0fd29d08e5a2a2319fc618644665c5381337a0cf0b
```

The input archive contained 192 files, including its v0.6.0 checksum manifest, and 105 Python files. It did not contain `.git` metadata, so this report does not claim an originating commit SHA.

## Changes in v0.6.1

- Fixed SQLite test-fixture resource leaks. The SQLite connection context manager commits or rolls back but does not close the connection; fixtures now use explicit connection closing. This removes delayed `ResourceWarning` noise and makes resource ownership deterministic.
- Hardened the shared scholarly HTTP transport: only the approved HTTPS API hosts on the default HTTPS port are accepted; malformed authorities/ports fail as input errors; caller-supplied headers are bounded, syntax-checked, and prohibited from overriding transport-critical headers.
- Added regression tests for nonstandard/malformed ports, unsafe header overrides, oversized header values and excessive header counts.
- Synchronized distribution metadata, four import-package versions, provider User-Agent strings, CI release assertion, README and release instructions to v0.6.1.
- Preserved the v0.6.0 schema and public data contracts. No database migration or destructive data change is introduced in this maintenance release.

## Validation results

| Check | Result | Scope / limitation |
|---|---|---|
| `PYTHONWARNINGS=error::ResourceWarning python -m pytest -q` | **179 passed, 1 skipped** | The one skip is the opt-in live Ollama integration requiring `OPTIC_TEST_OLLAMA_URL`. Resource warnings are treated as errors. |
| `python -m compileall -q src tests` | Passed | Python 3.13 environment. |
| Wheel build | Passed | `python -m pip wheel . --no-deps --no-build-isolation`. Build isolation was not exercised. |
| Fresh virtual-environment install | Passed | Wheel installed into a new venv; `pip check` reported no broken requirements. |
| Package versions/imports | Passed | `optic_core`, `optic_research_agent`, `optic_research_common`, `optic_research_monitor` and distribution metadata all report `0.6.1`. |
| CLI smoke checks | Passed | Monitor CLI, Agent CLI and Agent `cycle` help commands started successfully. |
| JSON/TOML/SVG/YAML parsing | Passed | 2 JSON, 2 TOML, 8 SVG and 10 YAML files parsed. |
| GitHub Action pin review | Passed | 16 workflow action references use full 40-character commit SHAs; no floating `@vN` action references found. |
| Markdown local references | Passed | Relative links and image references resolve within the release tree. |
| Release manifest | Passed | Every tracked release file is checked against its SHA-256 manifest entry. |

## Checks not represented as passes

- Ruff was not installed in the execution environment and was not reported as locally passed. CI is configured to run it after installing development dependencies.
- Mypy and pip-audit were not executed.
- Python 3.11 and 3.12 matrix jobs were not run locally; only Python 3.13 was available.
- Live Ollama, arXiv, Crossref, OpenAlex, Semantic Scholar, GitHub Issue publishing, and hosted GitHub Actions workflows were not executed. These remain deployment/integration checks.

## Compatibility and operational notes

- No persisted schema version changed in v0.6.1. Existing v0.6.0 Knowledge Store, memory, Agent and Monitor databases do not require migration for this release.
- The shared scholarly HTTP transport now rejects non-default ports. The supported public endpoints use standard HTTPS port 443; custom proxy/port deployments should use an explicitly reviewed transport rather than bypassing this restriction.
- The arXiv request interval remains process-local; multiple hosts sharing one network egress still require external coordination.
- This validation supports only the bounded behavior exercised by the local tests and checks. It is not a zero-defect guarantee, scientific validation, or an AGI/ASI claim.

## Release inventory

The release archive contains 193 files, including this report and the checksum manifest, of which 105 are Python files. The manifest covers every file except itself. The ZIP archive SHA-256 is supplied with the downloadable release artifact.
