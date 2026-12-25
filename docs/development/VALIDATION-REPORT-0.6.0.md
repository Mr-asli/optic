# OPTIC v0.6.0 — Release Validation Report

## Scope and source identity

This report describes the release archive assembled in this work session. The source was the user-supplied `optic-main.zip` with SHA-256:

```text
15c1cf14cc37e48593c5ff5bca297503addab98f0708f58a2f1d90efc526f1f
```

The input archive contained 178 files and 104 Python files. It did not contain a `.git` directory or source commit identifier; this release therefore does not claim a specific originating commit. The historical v0.5.2 review report remains unchanged. Its inventory (174 files / 81 Python files) does not match the supplied archive and is not reused as the v0.6.0 inventory.

## Implementation summary

- Advanced the distribution and four public import-package versions to `0.6.0` without renaming the established distribution `optic-research-monitor`.
- Migrated the Scientific Knowledge Store from schema 2 to schema 3 transactionally. The migration verifies retained current and historical payload digests before commit, preserves legacy payloads and timestamps, and records missing historical actor/reason metadata as unavailable rather than inventing it. Schema 1 retains its available current payload as a migration-time baseline because earlier version snapshots were not stored.
- Added append-only commit actor/reason fields and `version_entries()` while preserving the previous `version_history()` interface and `HypothesisStatus` values.
- Pinned newly committed Evidence to the exact Claim and Source versions visible in the same write transaction. A full-text Document pin is optional, must belong to the Evidence Source, and is never inferred from the Claim's original Document. Existing Evidence payloads remain readable and legacy records remain explicitly unpinned.
- Added defensive validation and numerically stable cosine scoring to the optional hybrid memory retriever.
- Improved selected electrostatic and kinetic-energy calculations to avoid avoidable intermediate floating-point overflow/underflow and cancellation; out-of-range final values fail explicitly.
- Exposed the existing Research Agent agenda-cycle API through a bounded CLI command and added an atomic JSON output path, natural-language arXiv query normalization, a within-process three-second arXiv request interval, and a read-only scheduled workflow. Candidate relevance remains lexical triage, not scientific-quality or truth assessment.
- Hardened Research Monitor Issue rendering for external text; split read-only discovery from the Issue-writing job; revalidated downloaded snapshots immediately before publication.
- Pinned GitHub Actions references to full commit SHAs, disabled persisted checkout credentials, and retained least-privilege job permissions.
- Added four GitHub Issue contribution forms, ready-to-publish anchor Issue drafts, and Open Frontier charter, ownership boundaries, lifecycle, and gateway documentation. Core remains the only canonical scientific knowledge store; no additional repository, database, or custom platform is introduced.

## Local validation results

| Check | Result | Scope / limitation |
|---|---|---|
| `python -m pytest -q` | **177 passed, 1 skipped** | The skipped test is the opt-in live Ollama integration; it requires `OPTIC_TEST_OLLAMA_URL`. |
| `python -m compileall -q src tests` | Passed | Executed with the available Python 3.13 interpreter. |
| Wheel build | Passed | `pip wheel . --no-deps --no-build-isolation`; build isolation could not be exercised offline because the environment could not resolve package indexes. |
| Clean virtual-environment install | Passed | Installed the generated wheel into a fresh Python 3.13 virtual environment; `pip check` reported no broken requirements. |
| Package imports and version check | Passed | `optic_core`, `optic_research_common`, `optic_research_agent`, and `optic_research_monitor` all imported and reported `0.6.0`. |
| CLI smoke checks | Passed | `optic-research --help`, `optic-research-agent --help`, `optic-research-agent cycle --help`, and `python -m optic_research_monitor --help`. |
| GitHub workflow and Issue form YAML | Passed | Parsed locally; the four new forms were checked for required GitHub Issue Form fields. Hosted runner execution remains outstanding. |
| GitHub Action pin review | Passed | Workflow references use full 40-character commit SHAs. The pinned checkout, setup-python, cache, artifact, and CodeQL refs were cross-checked against their official repository tag refs. |
| JSON / TOML / SVG syntax | Passed | All repository JSON and TOML documents parsed; all SVG files parsed as XML. |
| Markdown local references | Passed | Relative links and image references resolve within the release tree. |

## Checks not represented as passes

- Ruff was not installed in the local environment and could not be downloaded because package-index DNS access was unavailable. The CI workflow runs `ruff check src tests` after installation; this must be confirmed by hosted GitHub Actions after applying the archive.
- Mypy and pip-audit were not executed locally. They are optional development/security dependencies, not reported as passed checks. A future release policy may make either mandatory after evaluating its findings and maintenance cost.
- The Python 3.11 and 3.12 matrix jobs were not run in this local Python 3.13 environment.
- Live Ollama invocation, live arXiv/Crossref/OpenAlex/Semantic Scholar availability, GitHub Issue publishing, and hosted scheduled workflows were not executed in this archive-validation environment.
- GitHub Discussions and its categories are repository settings; maintainers must enable and configure them after applying the release.

## Migration and rollback

Before opening an existing schema 1 or 2 Knowledge Store with v0.6.0, create and verify a SQLite-consistent backup. Migration runs inside a transaction and aborts on invalid retained digests or unsupported schema versions. There is no automatic schema 3 downgrade. To roll back, stop writers and restore the pre-upgrade backup, including a consistent backup of WAL-backed data. Do not run an older application against schema 3 data without restoring the compatible database backup.

## Release inventory

The release ZIP is assembled from a clean source tree and contains **192 files, including the checksum manifest, of which 105 are Python files**. Python bytecode, test caches, build directories, virtual environments, and generated egg-info metadata are excluded. `RELEASE-MANIFEST-0.6.0.sha256` records SHA-256 for every release-tree file except the manifest itself and can be verified from the repository root with `sha256sum -c RELEASE-MANIFEST-0.6.0.sha256`. The ZIP archive SHA-256 is provided separately with the downloadable artifact.

## Engineering qualification

Passing tests and local package checks support the bounded behaviors exercised by those tests; they do not prove the absence of all defects, scientific validity of all stored claims, autonomous discovery, complete brain understanding, AGI, or ASI. Research-dependent roadmap items remain open. No model or workflow automatically promotes candidate research into validated Core knowledge or modifies production source code.
