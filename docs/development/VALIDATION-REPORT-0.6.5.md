# OPTIC v0.6.5 — Validation Report

**Status: validation candidate. Not Stable.**

This report covers the revised candidate built from the user-supplied v0.6.5 candidate ZIP. It does not replace the original v0.6.5 validation history; it records the scoped follow-up work and the validation actually executed for this archive.

## Input baseline and provenance

- Input archive: `optic-v0.6.5-candidate.zip`
- Input archive SHA-256: `c177c03d82a1a09f1649a8b2d868f2e9b1d95cc0f408476bec5bf0063bc98037`
- ZIP integrity: passed (`unzip -t`).
- Input release manifest: 216 entries; all listed file hashes verified.
- `pyproject.toml` version: `0.6.5`.
- Revised candidate release manifest: 219 entries; every listed file hash verified before packaging and again from the extracted archive.
- Build/test environment: CPython 3.13.5, Linux, pytest 9.0.2, pytest-cov 7.0.0.

## Scoped changes in this candidate revision

### SQLite Knowledge Store typing

- Added a `TypeVar` bounded by `KnowledgeRecord`.
- `_put` and `_record_status_transition` preserve the concrete `KnowledgeRecord` subtype in their signatures and return values.
- Removed `# type: ignore[return-value]` from the status-transition paths.
- Changed class-scope annotations shadowed by the `list()` method to `builtins.list[...]`.
- The evidence pinning step now copies the returned pin fields onto the original concrete record using `dataclasses.replace`; it does not replace the concrete record with the helper's `Evidence`-typed value.
- No persistence rules, SQL schema, transaction boundaries, locking, concurrency, commit/history semantics, or public Knowledge Store contracts were intentionally changed.

### MemoryRecord import validation

- Added `_memory_record_from_mapping`, a single explicit runtime decoder shared by `JsonMemoryStore.load()` and `migrate_json_memory()`.
- The decoder checks object shape, string keys, required non-empty text fields, optional `created_at`, `tags`, and `metadata` types, metadata keys, and unknown fields before constructing `MemoryRecord`.
- Omitted `created_at` is left to the dataclass default factory; omitted `tags` and `metadata` retain their existing defaults.
- Decoder and constructor input failures are surfaced as `PersistenceError`.
- No `cast`-only trust path or raw `MemoryRecord(**item)` unpack remains in these loaders.
- No `MemoryRecord` public field contract, Consolidation merge/conflict policy, JSON/SQLite storage schema, read path, or three-state memory architecture was changed.

### Redirect and XML ingestion controls

- Added adapter-specific tests for 301, 302, 307, and 308 for both Research Agent and Research Monitor.
- Each test checks the handler response, verifies the opener installs the adapter's no-redirect handler, and exercises a local HTTP server to prove the redirect target receives zero requests.
- Added stdlib Expat structural preflight in both adapters before `ElementTree.fromstring`: maximum nesting depth 64 and maximum element count 50,000.
- At this historical stage, the existing 5 MB response cap, UTF-8 validation, and DTD/entity rejection remained. The later defusedxml follow-up is recorded in the final verification addendum below.
- Agent and Monitor remain independent adapters with separate stores and lifecycles.

### Tests and lint-source cleanup

- Added tests for XML depth and element-count limits, proving ElementTree tree construction is not reached when either limit is exceeded.
- Added JSON/Migration parity tests for default values, malformed field types, unknown fields, and non-destructive failure.
- Corrected the existing idempotent alias replay test to replay the same `MemoryRecord` instance. Reconstructing the record with a fresh default timestamp was not an exact replay and could legitimately raise `PROVENANCE_CONFLICT`.
- Applied targeted test-source formatting and unused-import/unused-binding cleanup based on the previously reported Ruff diagnostics. No blanket `ruff --fix` was used.

## Executed validation

| Check | Result |
|---|---:|
| Focused redirect, XML, memory-loading, memory-conflict, M2/M3 and Knowledge Store tests | 133 passed |
| Full suite with `-W error` and coverage | 428 passed, 1 skipped, 0 failed |
| Full-suite duration on final extracted ZIP | 24.57 seconds |
| Total source statements | 5,534 |
| Missed source statements | 376 |
| Exact total line coverage | 93.2056% (93% rounded) |
| `python -m compileall -q src tests` | passed |
| Input ZIP integrity | passed |
| Input manifest verification | 216/216 entries passed |

The single skipped test is `tests/integration/test_ollama_live.py:11`; it requires `OPTIC_TEST_OLLAMA_URL`. No live Ollama endpoint was configured. The full test result above is from the revised source tree on Linux/Python 3.13.5. It is not a claim that the user has independently run this revised archive on Termux.

An editable installation attempt from the extracted archive could not complete because pip build isolation attempted to fetch `setuptools>=77` and DNS/package-index access was unavailable. The final extracted-archive pytest run imported the project through the repository's configured `pythonpath = ["src"]`; no claim of a successful post-revision editable install is made.

## Historical static-analysis status (pre-user-side verification)

Historical pre-user-side verification note: the isolated build environment did not contain `ruff`, `ty`, or `bandit`. Attempts to install tools from package sources were blocked by network/DNS availability. This describes that build environment only; it is superseded for current verification by the Termux API-review results recorded below.

The previous user-supplied v0.6.5 static-analysis run reported:

- `ruff check src`: clean on the pre-follow-up candidate;
- `ruff check tests`: 63 diagnostics, primarily E701/E702/F401/F841; the test files were edited in response, but a fresh Ruff run is still required to prove zero findings;
- `ty check src`: 18 diagnostics, including four Knowledge Store annotation/return-type issues and memory decoder typing issues. The affected code was changed in this revision, but `ty check src` must be rerun to establish that the total is now zero;
- Bandit 1.9.4: two LOW B405 import findings and two MEDIUM B314 ElementTree parsing findings in the two arXiv adapters. The previous scan had no B310 finding. A new scan was not possible in that historical build environment; the current findings are documented in the later Termux verification addenda.

### Historical XML/Bandit risk before the defusedxml follow-up

The Expat preflight enforces depth and element-count ceilings before ElementTree allocates the tree, and the feed size remains capped at 5 MB. This reduces exposure to deeply nested and element-heavy XML. It is not a formal proof against parser implementation defects, all CPU/resource exhaustion patterns, or vulnerabilities in the standard-library XML stack. At that historical stage, the Bandit scan reported B405/B314 findings. Those findings were superseded by the final defusedxml verification addendum. No claim of complete XML safety is made.

## Reproduction on the extracted archive

```bash
python -m pip install --no-deps -e .
python -m pytest -W error -q --cov=src --cov-report=term-missing --cov-report=json:coverage-clean.json
python -m compileall -q src tests
ruff check src tests
ty check src
bandit -r src -f json -o optic-bandit-0.6.5.json
```

Historical acceptance gates from the pre-Termux verification stage were:

1. `ty check src` exits successfully with zero diagnostics.
2. `ruff check src tests` exits successfully with zero diagnostics.
3. A fresh Bandit JSON report is reviewed; no warning is silenced merely to obtain a clean count.
4. The full `pytest -W error` suite remains green on the target Termux/Python environment.

## Historical release decision (before user-side verification)

At that stage, the revised candidate had a green functional suite, but static analysis and target-environment verification were still pending. This historical decision is superseded by the user-side verification addenda below. The release status remains **v0.6.5 Candidate — not Stable**.

## User-side final verification addendum — 2026-12-25

The following results were independently executed by the user on the
extracted revised candidate under Termux / Android / CPython 3.13.13.
These results supersede the earlier statements in this report that
static analysis and target-environment verification were still pending.

| Check | User-side result |
|---|---|
| Editable install (`pip install --no-deps -e .`) | Passed |
| `pip check` | No broken requirements |
| Full pytest with `-W error` and coverage | 433 passed, 1 skipped, 0 failed |
| Full-suite duration | 47.40 seconds |
| Source statements | 5,534 |
| Missed statements | 371 |
| Exact line coverage | 93.30% (93% rounded) |
| `ruff check src tests` | Passed; no findings |
| `ty check src` | Passed; no diagnostics |
| Bandit 1.9.4 | 4 findings: 2 LOW B405 and 2 MEDIUM B314; all HIGH confidence |
| `compileall` | Previously passed; not rerun in this final pass |

The skipped test remains `tests/integration/test_ollama_live.py:11`,
which requires `OPTIC_TEST_OLLAMA_URL`. No live Ollama integration
was executed.

### Additional XML regression coverage

Five additional tests were added after the earlier 428-test run:

- Full Agent fetch rejects excessive XML nesting before ElementTree parsing.
- Full Monitor parsing rejects excessive XML nesting before ElementTree parsing.
- Full Agent fetch rejects external entity declarations.
- Full Monitor parsing rejects external entity declarations.
- Full Agent fetch rejects malformed XML through its controlled error path.

The XML limits test module reports 9 passed. The subsequent full suite
reports 433 passed, 1 skipped, and 0 failed.

### Historical Bandit findings (pre-defusedxml)

The fresh user-side Bandit 1.9.4 JSON scan reports:

| Finding | Severity | Confidence | Count |
|---|---|---|---:|
| B405 — ElementTree import | LOW | HIGH | 2 |
| B314 — ElementTree.fromstring | MEDIUM | HIGH | 2 |
| B310 | — | — | 0 |

No `nosec` suppression or Bandit exclusion was introduced.
At that historical stage, the XML parser findings were open security-review items.

### Release decision

The candidate remains **v0.6.5 Candidate — not Stable**.
Functional tests, Ruff, and ty passed in the user's Termux environment.
The four Bandit findings were documented residual risks at that historical stage.
The live Ollama integration remains unexecuted.

## API review verification addendum — 2026-12-25

This verification was performed after applying the API review patch
to the extracted v0.6.5 revision candidate.

Environment:
- Android / Termux
- CPython 3.13.13
- pytest with warnings treated as errors

| Check | Result |
|---|---:|
| Full test suite (`pytest -W error`) | 462 passed, 1 skipped, 0 failed |
| Full-suite duration | 48.16 seconds |
| Source statements | 5,559 |
| Missed statements | 374 |
| Exact line coverage | 93.2722% (93% rounded) |
| Ruff (`src tests`) | Passed; no findings |
| ty (`src`) | Passed; no diagnostics |
| Bandit | 4 findings; 2 LOW and 2 MEDIUM |
| Bandit HIGH severity findings | 0 |

The skipped test remains
`tests/integration/test_ollama_live.py:11`, which requires
`OPTIC_TEST_OLLAMA_URL`. No live Ollama integration was executed.

The API review focused tests passed:
- Models, Engine, Store: 41 passed.
- Agent, CLI, shared research sources, Monitor, Dashboard and publisher:
  125 passed.

These focused runs are reported separately and are not added to the
full-suite count because test overlap may exist.

### Historical Bandit findings (pre-defusedxml)

| Finding | Severity | Confidence | Count |
|---|---|---|---:|
| B405 — ElementTree import | LOW | HIGH | 2 |
| B314 — ElementTree.fromstring | MEDIUM | HIGH | 2 |
| B310 | — | — | 0 |

No `nosec` suppression or Bandit exclusion was introduced.
The XML parser findings were documented residual security risks at that historical stage.

The previous 433-pass user-side verification remains historical evidence.
This 462-pass run is the latest full-suite result after the API review patch.

`compileall` was not rerun after this API review patch and is not claimed
as part of this verification.

### Release decision

The candidate remains **v0.6.5 Candidate — not Stable**.
The latest functional suite, Ruff and ty checks passed on Termux.
The four Bandit findings were open security-review items at that historical stage.
The live Ollama integration remains unexecuted.


## Final URL provenance and Termux verification addendum — 2026-12-25

This addendum records the latest user-executed validation after the
URL provenance evidence guard and the SQLite merge test correction.

Environment: Android / Termux / CPython 3.13.13.

| Check | Latest user-side result |
|---|---:|
| Full pytest suite with `-W error` | 480 passed, 1 skipped, 0 failed |
| Full-suite duration | 49.09 seconds |
| Source statements | 5,587 |
| Missed source statements | 373 |
| Exact line coverage | 93.3238% (93.32% rounded) |
| `ruff check src tests` | Passed; no findings |
| `ty check src` | Passed; no diagnostics |
| Bandit | 4 findings |
| Bandit HIGH severity | 0 |

The skipped test remains
`tests/integration/test_ollama_live.py:11`, which requires
`OPTIC_TEST_OLLAMA_URL`. No live Ollama integration was executed.

The latest Bandit 1.9.4 JSON scan reports:

| Finding | Severity | Confidence | Count |
|---|---|---|---:|
| B405 — ElementTree import | LOW | HIGH | 2 |
| B314 — ElementTree.fromstring | MEDIUM | HIGH | 2 |
| B310 | — | — | 0 |

Bandit scanned 6,729 lines of code; no `nosec` lines were present, zero files were skipped, and zero potential issues were skipped due to exclusions.
No Bandit suppression or exclusion was introduced.

The four XML findings were open security-review items at that historical stage. The existing
Expat preflight, byte limit, depth and element limits, and DTD/entity
rejection are defense-in-depth controls; they do not prove complete
XML parser security.

The 480-pass run supersedes the earlier 462-pass and 433-pass results
for current validation status. Earlier results remain historical records.

This addendum does not claim that `compileall`, editable installation,
`pip check`, or live Ollama integration were rerun in this final pass.

Release status remains **v0.6.5 Candidate — not Stable**.


## Final defusedxml verification addendum — 2026-12-25

This addendum records the latest user-executed validation after the XML parser
hardening follow-up and the final typing correction.

Environment:
- Android / Termux
- CPython 3.13.13
- pytest with warnings treated as errors

### XML parser and dependency changes

- Added the runtime dependency `defusedxml>=0.7.1,<0.8`.
- The selected and tested dependency version is `defusedxml==0.7.1`.
- Both arXiv adapters now use `defusedxml.ElementTree` as their tree parser.
- Parsing explicitly enables `forbid_dtd=True`, `forbid_entities=True`,
  and `forbid_external=True`.
- The Expat structural preflight remains in place as an independent
  defense-in-depth layer.
- Existing response-size, UTF-8, nesting-depth, element-count, and
  no-redirect controls remain in place.
- Agent and Monitor continue to use separate adapters and lifecycles.
- Two additional defense-in-depth tests verify that defusedxml rejects
  DTD/entity input even when the Expat preflight is bypassed in the test.
- No Bandit suppression, `nosec` annotation, or exclusion was introduced.

### Latest user-side validation

| Check | Latest result |
|---|---:|
| Full pytest suite with `-W error` | 493 passed, 1 skipped, 0 failed |
| Full-suite duration | 57.87 seconds |
| Source statements | 5,588 |
| Missed source statements | 371 |
| Covered source statements | 5,217 |
| Previous coverage measurement (490-pass run) | 93.36% |
| `ruff check src tests` | Passed; no findings |
| `ty check src` | Passed; no diagnostics |
| Bandit 1.9.4 | No issues identified |
| Bandit lines scanned | 6,743 |
| Bandit HIGH findings | 0 |
| Bandit MEDIUM findings | 0 |
| Bandit LOW findings | 0 |

The skipped test remains `tests/integration/test_ollama_live.py:11`;
it requires `OPTIC_TEST_OLLAMA_URL`. No live Ollama integration was executed.

`pip check` previously reported no broken requirements after installing
the selected defusedxml dependency. The focused XML, arXiv security, and
arXiv adapter tests passed: 70 passed.

`compileall` passed after the parser patch and before the final typing-only
annotation correction. It is not claimed as rerun after that final correction.

The latest full-suite result supersedes the earlier 480-pass result for
current functional validation. Earlier results remain historical records.

### Current security interpretation

The latest Bandit scan reports zero findings. This supersedes the earlier
B405/B314 findings for the current source tree. It does not prove that the
XML parser is free from all implementation defects or resource-exhaustion
risks. The documented parser limits and defense-in-depth controls remain
necessary.

### Release decision

The release remains **v0.6.5 Candidate — not Stable**.
This addendum records validation results; it is not release approval.


The 493-pass validation run did not include a new coverage measurement. The 93.36% figure belongs to the preceding 490-pass run.


## Final URL, Knowledge Store migration, and manifest verification addendum — 2026-12-25

This addendum records the latest user-executed source validation and the
subsequent release-manifest verification on the release branch.

Environment:
- Android / Termux
- CPython 3.13.13

### Source and regression changes

- Research Agent URL canonicalization now rejects raw whitespace and
  Unicode control characters before parsing. It does not silently strip
  raw input. Percent-encoded path data such as `%20` remains valid.
- Knowledge Store metadata-less recovery and schema-1 migration verify
  that an existing current-version snapshot matches the current record.
  Schema-2 migration rejects conflicting or missing current snapshots.
  These checks fail closed and preserve transactional migration behavior.
- Regression tests cover the URL inputs and migration conflict cases.
- The Knowledge Store schema remains v3; no public knowledge-record
  contract or Wake/Consolidation/Dreaming boundary was changed.

### Latest full test and static-analysis results

| Check | Latest user-side result |
|---|---:|
| Full pytest suite with `-W error` | 508 passed, 1 skipped, 0 failed |
| Full-suite duration | 53.56 seconds |
| `ruff check src tests` | Passed; no findings |
| `ty check src` | Passed; no diagnostics |
| Bandit source scan (`bandit -q -r src -f screen`) | Passed; no findings reported |
| `git diff --check` | Passed |

The skipped test remains
`tests/integration/test_ollama_live.py:11`, which requires
`OPTIC_TEST_OLLAMA_URL`. No live Ollama integration was executed.

No new coverage measurement was produced for the 508-pass run.
Previously recorded coverage percentages belong to earlier test runs
and must not be attributed to this run. This addendum does not claim
that editable installation, `pip check`, or `compileall` were rerun
during this final 508-pass validation.

### Release manifest verification

The updated `RELEASE-MANIFEST-0.6.5-xml-security.sha256` was checked
independently against the working tree:

| Check | Result |
|---|---:|
| Unique manifest entries | 224 |
| Verified file hashes | 224 / 224 |
| Git-tracked files | 225 |
| Tracked files omitted from the manifest | 0, excluding the manifest itself |
| Manifest paths not tracked by Git | 0 |
| Missing files, duplicate paths, or hash mismatches | 0 |

The manifest intentionally does not contain its own hash. It covers
all other tracked files in the release tree.

### Git and hosted validation boundary

The release branch `release/v0.6.5-xml-security` was pushed through
commit `53eda83c1f6c99bac21db390fac54a8861d66574`, and the remote
branch SHA was confirmed to match that commit.

Previously successful CI and CodeQL runs were associated with the
earlier commit `177f5f2`; they are not evidence of hosted validation
for commit `53eda83` or the documentation changes in this addendum.
CI and CodeQL must be rerun against the final documentation commit.

### Release decision

The release remains **v0.6.5 Candidate — not Stable**.
This addendum records test and integrity evidence; it is not release
approval. The live Ollama integration remains unexecuted.
