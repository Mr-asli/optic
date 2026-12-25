# OPTIC 0.6.5 Candidate — Research Agent URL Identity and Provenance Follow-up

**Status:** Candidate follow-up; not Stable
**Project version:** 0.6.5 (unchanged)
**Research Agent SQLite schema:** 2 (unchanged)
**Input archive:** `optic-v0.6.5-candidate-revision.zip`
**Input archive SHA-256:** `0e5f048cd011c6d02f3c180cdde6ed65adee30dac696a1669616520daba68c42`

## Scope and design

This follow-up is limited to Research Agent URL identity, source provenance, its Engine/Store tests, and the associated documentation and validation artifacts. No changes were made to OPTIC Core, Runtime, Memory, Research Monitor, configuration, project dependencies, or database schema.

The former Engine-local `_canonical_url` policy was moved without changing its normalization behavior to `optic_research_agent.urls.canonical_url`. It validates HTTP(S) URLs without embedded credentials or invalid ports, lowercases scheme and netloc, removes trailing path slashes and fragments, and preserves the query string.

The exact URL supplied by a `ResearchSource` remains on the `ResearchItem`. Canonical URLs are used only as identity keys for `run`, `run_cycle`, conflicting-ID detection, and Store comparisons. Deduplication retains the first source-provided item and does not rewrite its URL.

The Store validates incoming URLs before insertion. Candidate records may be updated with a canonical-equivalent URL representation. For a record in `reviewed`, `accepted`, `rejected`, or `deferred`, if the incoming URL text differs but has the same canonical identity, `upsert` returns without writing anything. The complete existing payload, assessment, status, `updated_at`, and review-event history are preserved when the URL is the only textual difference. Before accepting this no-op, the Store compares the incoming and stored evidence payloads after excluding the URL field. Any other evidence difference is rejected with `ValueError`; the rejection is atomic and leaves the complete stored record unchanged. A different canonical identity is rejected. Existing same-text URL behavior and the existing evidence-replacement guard remain in place.

No migration was added. `ResearchStore.SCHEMA_VERSION` remains 2.

## Files changed

- `src/optic_research_agent/urls.py` — new shared URL canonicalization policy.
- `src/optic_research_agent/engine.py` — shared canonical identity for `run` and `run_cycle`; preserve source URL in collected evidence.
- `src/optic_research_agent/store.py` — validate URLs, compare canonical identity, candidate equivalent-URL updates, and reviewed-record strict no-op.
- `tests/test_research_agent_engine.py` — source URL preservation, source deduplication, and run-cycle canonical deduplication.
- `tests/test_research_agent_store.py` — candidate updates, four human-status snapshot no-ops, different-URL atomic rejection, malformed URL handling, and schema-v2 compatibility.
- `tests/test_m2_m3_research_agent.py` — update the existing provenance assertion to expect the original source URL rather than a canonical rewrite.
- `docs/research-agent/USAGE.md` — document URL identity and provenance behavior.
- `docs/development/coverage-url-fix-changed-modules.json` — focused coverage result for the three changed modules.
- `docs/development/URL-PROVENANCE-FIX-0.6.5-CANDIDATE-REPORT.md` — this report.
- `RELEASE-MANIFEST-0.6.5-url-fix.sha256` — regenerated release manifest for this follow-up archive.

## Regression coverage

The new and updated tests verify:

1. The original Source URL is preserved in Research Agent results and persistence.
2. Canonical-equivalent Source URLs deduplicate to one record in `run` and `run_cycle`.
3. Candidate URL updates with equivalent canonical identity are accepted.
4. Each of `reviewed`, `accepted`, `rejected`, and `deferred` receives a full before/after SQLite snapshot comparison for equivalent-URL no-op behavior.
5. The snapshot includes raw payload, assessment, status, `updated_at`, and all review-event columns including event IDs.
6. Different canonical URLs are rejected without modifying the row or review history.
7. Unsupported schemes, embedded credentials, malformed authorities, and invalid ports are rejected before new inserts or updates.
8. An existing schema-version-2 database opens and remains at version 2 without a new migration.
9. Existing Research Agent Engine, Store, and wider project regression tests remain enabled.

## Validation actually executed in the build environment

Environment: CPython 3.13.5, Linux.

| Check | Result |
|---|---:|
| Focused Engine/Store/M2-M3 tests with `-W error` | 97 passed |
| Focused coverage of `engine.py`, `store.py`, and `urls.py` | 96% (221 statements, 8 missed) |
| Full project suite with `-W error` | 476 passed, 1 skipped, 0 failed; 31.68 seconds |
| `python -m compileall -q src tests` | Passed |
| Schema version assertion | Passed; remains 2 |
| Final ZIP re-extraction and full-suite rerun | 476 passed, 1 skipped, 0 failed |
| Final release manifest | 233 file hashes verified |

The single skipped test is `tests/integration/test_ollama_live.py`; it requires `OPTIC_TEST_OLLAMA_URL`. No live Ollama endpoint was configured.

A full-project coverage run was attempted, but coverage instrumentation did not complete reliably in this runner. Therefore no full-project coverage percentage is claimed for this follow-up. The attached JSON is specifically the focused coverage report for the changed Engine, Store, and URL modules; it is not whole-project coverage.

### Static-analysis tools not available in this runner

Fresh Ruff, `ty`, and Bandit scans could not be executed: none of the three tools is installed in the runner, and installing them from the package index failed because DNS/network access was unavailable. No warning was suppressed and no dependency was added to work around this limitation.

The preceding v0.6.5 validation record documented four Bandit findings (two LOW B405 and two MEDIUM B314). Those are historical findings, not a fresh scan of this follow-up. A new Bandit run, plus `ruff check src tests` and `ty check src`, remains required in Termux or another environment with those tools installed.

## Input archive manifest observation

The input ZIP itself passed ZIP CRC/integrity validation. Its pre-existing `RELEASE-MANIFEST-0.6.5.sha256` had 12 mismatches among its listed entries before this follow-up's edits. The new `RELEASE-MANIFEST-0.6.5-url-fix.sha256` is regenerated from the final packaged tree and independently verified against every listed file. The historical manifest is retained unchanged for traceability.

## Release decision and remaining work

This is **v0.6.5 Candidate**, not Stable. The functional suite and scoped coverage pass in the Linux build environment, but fresh Ruff, `ty`, and Bandit results are still outstanding. The user must run the supplied Termux verification sequence on Android / Python 3.13.13 and return the actual output before any Stable decision.

No GitHub repository, branch, pull request, or remote was modified.


## Final Termux verification addendum — 2026-12-25

After the URL provenance evidence guard and the SQLite merge test
correction, the user executed the full suite on Android / Termux /
CPython 3.13.13:

| Check | Result |
|---|---:|
| Full pytest suite with `-W error` | 480 passed, 1 skipped, 0 failed |
| Duration | 49.09 seconds |
| Whole-project source statements | 5,587 |
| Missed statements | 373 |
| Exact whole-project coverage | 93.3238% |
| Ruff (`src tests`) | Passed; no findings |
| ty (`src`) | Passed; no diagnostics |

The skipped test is the live Ollama integration and requires
`OPTIC_TEST_OLLAMA_URL`. No live Ollama endpoint was configured.

The latest Bandit scan reports four findings: two LOW B405 import
findings and two MEDIUM B314 parsing findings, all with HIGH
confidence. No HIGH-severity finding, B310 finding, `nosec`
suppression, or Bandit exclusion was reported.

### Human-reviewed record evidence guard clarification

For records in `reviewed`, `accepted`, `rejected`, or `deferred`:

1. A canonical-equivalent URL text change is a strict no-op only
   when all other evidence payload fields match.
2. The comparison excludes only the URL field.
3. If any other evidence field differs, the operation raises
   `ValueError`.
4. Both accepted no-op and rejected operation preserve the complete
   existing record and review-event history.
5. The Store schema remains version 2; no migration is introduced.

The latest 480-pass Termux run supersedes the earlier 476-pass
Linux build result and earlier 462-pass Termux result for current
functional validation. Historical results remain preserved.

Release status remains **v0.6.5 Candidate — not Stable**.
