# OPTIC v0.6.3 — Deep Audit and Release Validation

## Source identity

- Input archive: `optic-v0.6.2.zip`.
- Input archive SHA-256: `e1805104c47b03107bffe4c2dac93274eef0cf2975c4b3c047ecb328d3774ba2`.
- The ZIP passed archive integrity testing and its complete v0.6.2 per-file manifest was verified before changes.
- The input archive contains no `.git` metadata; no originating commit SHA is asserted.

## Baseline and final test results

| Measurement | v0.6.2 baseline | v0.6.3 result |
|---|---:|---:|
| Tests passed | 189 | **345** |
| Tests skipped | 1 | **1** |
| Tests failed | 0 | **0** |
| Source line coverage | 81% | **94%** |
| Statements measured | — | 5,282 |
| Uncovered statements | — | 342 |

Command used for the final run:

```bash
pytest -W error --cov=src --cov-report=term-missing
```

The single skip is the opt-in live Ollama integration test, which requires `OPTIC_TEST_OLLAMA_URL`. Warnings were promoted to errors for the complete test run.

## High-priority coverage

| Area | Measured line coverage |
|---|---:|
| Shared scholarly HTTP transport | **100%** |
| OpenAI-compatible adapter | **100%** |
| Native Ollama adapter | **100%** |
| Research Monitor arXiv ingestion | **100%** |
| Research Monitor GitHub publisher | **100%** |
| Scientific Knowledge Store | **90%** |
| Discovery pipeline | **95%** |
| Constructive improvement evaluation | **100%** |
| SQLite episodic memory | **94%** |
| JSON memory consolidation | **94%** |
| Research Agent engine | **96%** |
| Research Agent store | **98%** |
| Research Monitor change tracker | **97%** |

The overall source coverage target of 90% was exceeded. The security-sensitive HTTP/provider modules listed above have 100% line coverage in this deterministic local run. Some persistence and migration modules remain below the separately requested 95% error-path target (for example, Knowledge Store 90% and JSON-to-SQLite migration 92%); this report does not claim that every individual error-path category reached 95%.

## Confirmed defects corrected

1. **SQLite memory integrity:** `SQLiteMemoryStore` persisted a `content_digest` but did not compare it with the reconstructed record when reading rows. The digest is now verified in load, merge, and legacy-import reads. A changed content payload with the original digest fails closed with `PersistenceError`.
2. **Research Monitor history integrity:** the change tracker compared a new observation with a persisted payload without first verifying the payload against its stored fingerprint. It now verifies the SHA-256 fingerprint and requires the decoded payload to be an object before computing changed fields. A corrupt payload aborts the transaction rather than being classified as unchanged.
3. **HTTP protocol failures:** incomplete/malformed HTTP protocol exceptions are now normalized at the shared research transport, OpenAI-compatible adapter, and Ollama adapter boundaries.
4. **OpenAI-compatible endpoint validation:** surrounding base-URL whitespace is normalized; port zero and overlong URLs are rejected; API keys reject all ASCII control characters; cookie and other reserved headers cannot be overridden.
5. **Ollama endpoint validation:** port zero and overlong base URLs are rejected; API keys are bounded and reject ASCII control characters.
6. **Shared scholarly headers:** control characters, case-insensitive duplicate custom headers, cookies, and proxy-authorization overrides are rejected. The documented OpenAlex bearer `Authorization` header remains supported.
7. **GitHub publishing credentials:** tokens containing ASCII control characters are rejected before request construction. Publisher method type validation is explicit.
8. **Research Agent arXiv timeout:** conversion of an extremely large integer timeout is now guarded and produces a controlled `ValueError` rather than leaking `OverflowError`.
9. **Agent journal read limit:** `SQLiteAgentJournal.list_events()` previously rejected its default `limit=1000` when the journal was configured with a smaller `max_events_per_run`. Read pagination is now independently bounded to 1,000; the configured per-run event cap remains enforced on writes.
10. **Unhashable selector inputs:** non-string event types, publisher methods, knowledge record kinds, and research assessment statuses now produce controlled validation errors rather than leaking `TypeError` from set membership.

Every production-code correction above has a regression test that exercises the former failure mode.

## Architecture, data, and compatibility review

- No SQLite schema version was changed and no automatic data migration was introduced.
- The existing schema-3 Knowledge Store, evidence version pins, `HypothesisStatus`, append-only history contracts, and public record types remain unchanged.
- SQLite memory integrity uses the `content_digest` column already present in prior releases; no new column or migration is needed.
- Research Monitor integrity uses the existing stored fingerprint and payload; no new table or schema is introduced.
- Existing `run`, `cycle`, `review`, and `list` CLI command shapes remain intact.
- Research Agent and Research Monitor retain separate stores and lifecycles.
- Wake, Consolidation, and Dreaming boundaries remain unchanged.
- `config/research.toml` is byte-identical to the input archive. No configuration defaults were changed.
- Existing scientific calculation algorithms and approved branding assets were not changed.

## Packaging and environment validation

- `python -m compileall -q src tests`: passed.
- Wheel build: passed; output `optic_research_monitor-0.6.3-py3-none-any.whl`.
- Editable installation in a fresh virtual environment: passed using `--no-build-isolation --no-deps` because the environment could not reach the package index to provision build/dev dependencies.
- Wheel installation into that fresh environment: passed.
- `pip check` in the isolated fresh environment after removing the temporary global-tool path: no broken requirements found.
- All four import packages report version `0.6.3`.
- `optic-research --version`, `optic-research-agent --help`, and `python -m optic_research_monitor --help`: passed.

The exact command `pip install -e ".[dev]"` was not completed: the environment lacked Ruff and Mypy and could not reach the package index. Ruff, Mypy, and `pip-audit` were not run and are not represented as passes.

## File, workflow, and documentation validation

- JSON, TOML, YAML, and SVG files were parsed successfully.
- GitHub Actions references were checked for full 40-character commit SHAs.
- Local Markdown links and image references were checked against the release tree.
- Source and test modules were compiled.
- The release ZIP contains 209 files; its SHA-256 manifest covers all 208 non-manifest files and was verified after clean extraction.

## Checks not represented as passes

- Live Ollama invocation was skipped because no `OPTIC_TEST_OLLAMA_URL` was configured.
- Live arXiv, Crossref, OpenAlex, Semantic Scholar, and GitHub Issue publishing were not executed.
- Hosted GitHub Actions and Python 3.11/3.12 CI matrix jobs were not run locally; this environment used Python 3.13.
- Ruff, Mypy, and `pip-audit` remain outstanding because the tools were unavailable and package-index access was unavailable.
- A 94% line-coverage result is not proof of zero defects, complete branch coverage, live-provider compatibility, scientific validity, or AGI capability.

## Operational notes

Back up SQLite memory and knowledge databases before upgrading a live deployment, even though this release does not change their schemas. Verify `RELEASE-MANIFEST-0.6.3.sha256` after extraction. Compare the release directory with the user's working clone before replacing files; do not extract over uncommitted local changes.
