# OPTIC v0.6.3 — Deep Audit Record

## Audit basis

- Input: `optic-v0.6.2.zip`.
- Input SHA-256: `e1805104c47b03107bffe4c2dac93274eef0cf2975c4b3c047ecb328d3774ba2`.
- The input ZIP passed CRC/integrity testing; its v0.6.2 per-file manifest was verified before editing.
- The archive contains no `.git` directory; this audit does not infer a commit SHA.

## Review scope

The audit inventoried and compiled the complete Python source and test trees, then reviewed the provider/network boundaries, SQLite memory and scientific knowledge persistence, migrations, provenance and digest checks, Research Agent/Monitor stores, CLI entry points, discovery and improvement workflows, CI workflow permissions/action pins, packaging metadata, current architecture/provider/schema documentation, issue forms, SVG assets, and local Markdown references.

The v0.6.2 baseline measured 81% source line coverage with 189 passing tests and one opt-in skip. The v0.6.3 final run measured 94% source line coverage across 5,282 statements, with 345 passing tests, one opt-in skip, and no failures.

## Findings and disposition

| Finding | Risk | Disposition |
|---|---|---|
| SQLite memory `content_digest` was stored but not verified on reads | Persisted memory could be silently altered and still returned | Fixed; digest verification added to all row materialization paths and regression-tested |
| Monitor stored payload was compared without verifying its fingerprint | Corrupt historical state could be mistaken for an unchanged item | Fixed; fingerprint and object-shape checks precede comparison |
| HTTP incomplete-read/protocol exceptions could escape provider-specific error normalization | Inconsistent error behavior at network boundaries | Fixed; `http.client.HTTPException` is normalized and tested |
| OpenAI-compatible base URL retained leading whitespace after validating a stripped copy | Validated URL and actual request URL could differ | Fixed; stored URL is normalized |
| OpenAI-compatible/Ollama endpoints accepted port zero and unbounded URL strings | Invalid endpoint configuration reached request construction | Fixed; port zero and URLs over 8,192 characters are rejected |
| API keys and GitHub tokens did not reject every ASCII control character | Header construction could receive non-printing control bytes | Fixed; control characters are rejected before request creation |
| Shared scholarly headers did not reject cookies, proxy authorization, or case-insensitive duplicate names | Unnecessary credential/transport-header injection surface | Fixed; denylist and duplicate validation added while retaining OpenAlex bearer authorization |
| Agent arXiv timeout conversion could overflow on an extreme integer | Uncontrolled `OverflowError` from constructor input | Fixed; conversion is guarded and covered |
| Journal default read limit conflicted with a smaller configured write cap | A valid journal could not be read using its default method call | Fixed; read limit is independently bounded at 1,000 |
| Several selector inputs could be unhashable | Raw `TypeError` escaped validation boundaries | Fixed for journal event types, publisher methods, knowledge kinds, and research status selectors |

## Regression and coverage evidence

The test suite was expanded across:

- HTTP header validation, duplicate detection, control characters, redirects, retries, timeout conversion, malformed JSON, protocol exceptions, and response bounds.
- OpenAI-compatible and Ollama endpoint validation, credential safety, provider error normalization, response-shape validation, and response/request bounds.
- GitHub publisher URL/token/method/timeout/payload validation, safe Markdown helpers, response handling, and publication limits.
- Monitor arXiv parsing, response bounds, timeout/pause behavior, source adapters, dashboard output, snapshot storage, tracking history, and corruption detection.
- Research Agent source normalization, models, lifecycle engine, SQLite store, review history, CLI profiles, atomic output, and cycle/run commands.
- Knowledge Store version pins, digest verification, migration recovery, status gates, relationships, and pagination.
- Memory JSON/SQLite persistence, atomic writes, duplicate consolidation, legacy migration, content digest verification, and failure cleanup.
- Cognition, scientific domains, eight-stage discovery, and constructive improvement evaluation/promotion.

Measured line coverage for the most sensitive modules is 100% for shared HTTP, OpenAI-compatible, Ollama, Monitor arXiv, and GitHub publisher. Knowledge Store is 90%; discovery pipeline is 95%; improvement evaluation is 100%; SQLite memory is 94%; Research Agent engine/store are 96%/98%; Monitor tracking is 97%.

## Architecture and compatibility decisions

- No schema migration was necessary or introduced.
- The existing SQLite memory `content_digest` and Monitor `fingerprint` fields were already persisted; the defect was missing verification, not missing schema.
- The Knowledge Store's schema-3 contract, record types, evidence pins, history API, and `HypothesisStatus` remain unchanged.
- Research Agent and Research Monitor retain separate lifecycles and stores.
- Existing CLI command names and established flat `run` JSON output remain compatible.
- `config/research.toml` was compared byte-for-byte with the input archive and is unchanged.
- Existing scientific formulas, brand assets, and project configuration defaults were not modified.

## Remaining limitations

- The overall source line-coverage target of 90% is met (94%). The separately requested 95% threshold for every error-path category is not claimed: selected persistence/migration modules remain in the 90–94% range.
- Ruff, Mypy, and pip-audit were unavailable and could not be installed because package-index access was unavailable.
- Live Ollama, scholarly APIs, GitHub publishing, hosted CI, and Python 3.11/3.12 matrix jobs were not executed.
- The one live Ollama integration test remains opt-in and was skipped.

This audit is evidence of measured local validation, not a zero-defect guarantee, scientific validation, or an AGI/ASI claim.
