# OPTIC v0.6.5 — arXiv Ingestion Security Review

## Scope

This review covers only the arXiv source adapters in:

- `src/optic_research_agent/arxiv.py`
- `src/optic_research_monitor/arxiv.py`

The Research Agent and Research Monitor remain independent components with separate models, stores, and lifecycle behavior. Their public `ResearchItem` models were not narrowed to arXiv-only identifiers. Validation is performed at each arXiv adapter boundary.

## Network request policy

Both adapters construct a dedicated `urllib` opener with a redirect handler whose `redirect_request()` returns `None`. The adapters do not use the default `urlopen()` redirect behavior. HTTP 301, 302, 307, and 308 responses fail as request errors; no second destination is followed.

The dedicated regression tests cover both adapters and all four status codes. For each combination, they verify the handler returns `None`, the opener is built with the adapter's handler, and a real local HTTP server sees one request to `/start` and zero requests to `/destination`.

The request destination remains the fixed HTTPS arXiv API endpoint. Redirect prohibition is defense in depth and prevents a response from moving the request to another host or scheme.

## Atom identifier and link validation

The adapter validates the Atom `<id>` URL before creating an item:

- Hostname must be exactly `arxiv.org` (case-insensitive hostname comparison); suffix lookalikes such as `arxiv.org.evil.example` are rejected.
- The scheme must be HTTP or HTTPS for the Atom identifier. The port must be absent or the default port for that scheme.
- User information, query strings, fragments, percent escapes, backslashes, explicit empty ports, whitespace, and control characters are rejected.
- The path must be an `/abs/` path containing a supported modern (`YYMM.NNNN[N]`) or legacy (`category/NNNNNNN`) identifier, optionally followed by a positive `vN` suffix.
- Invalid entries are skipped; they are not converted into apparently valid ResearchItems.

Monitor alternate links have a stricter rule: HTTPS only, exact `arxiv.org` authority, and the same base paper identifier as the Atom `<id>`. A version suffix may differ, but a different paper cannot be substituted through the alternate link. When an alternate link fails validation, the canonical arXiv URL is used.

The Monitor's persisted `ResearchItem.id` retains a valid version suffix. Version normalization is applied only to the canonical display URL by removing a terminal `vN` suffix; it does not split on an arbitrary letter `v` and does not alter the stored identifier. Legacy IDs such as `astro-ph/9901001v3` remain supported.

## XML parser controls and remaining risk

Both arXiv adapters use `defusedxml.ElementTree` for final tree parsing.
The runtime dependency is constrained in `pyproject.toml` as:

`defusedxml>=0.7.1,<0.8`

The selected and tested version for this candidate is `defusedxml==0.7.1`.
The adapters call the parser with DTD, entity, and external-entity processing
explicitly forbidden:

- `forbid_dtd=True`
- `forbid_entities=True`
- `forbid_external=True`

Before tree construction, both adapters also run a structural preflight
using the standard-library Expat parser. The preflight:

- rejects more than 50,000 start-element events;
- rejects nesting deeper than 64 levels;
- rejects DTD and entity declarations;
- refuses external entity references.

Additional ingestion controls remain:

- response bodies are capped at 5 MB;
- input must decode as UTF-8;
- HTTP redirects are not followed;
- Atom-feed root checks and bounded entry limits are applied
  (Agent limit from the request; Monitor maximum 100).

The Expat preflight and defusedxml parser provide separate layers of
validation. Tests cover excessive depth and element counts, DTD/entity
rejection, malformed XML handling, harmless declaration-like text inside
comments and CDATA, and defusedxml rejection when the preflight is bypassed
in the test.

These controls reduce exposure but do not constitute a formal proof of
complete XML security. They cannot rule out every parser implementation
defect, CPU or memory exhaustion pattern, or vulnerability in the runtime
and its dependencies. No claim that arbitrary XML is safe is made.

## Historical Bandit findings (pre-follow-up candidate)

The previous user-run Bandit 1.9.4 scan on the pre-follow-up v0.6.5 candidate reported:

| Finding | Severity / confidence | Location | Follow-up |
|---|---|---|---|
| B405 (`xml.etree.ElementTree` import) | LOW / HIGH | both arXiv adapters | Retained; import warning is not suppressed. |
| B314 (`ElementTree.fromstring`) | MEDIUM / HIGH | both arXiv adapters | Retained; structural preflight and size/declaration controls were added, but warning remains reviewable. |
| B310 (`urlopen`) | none in that scan | previous network call sites | Earlier redirect hardening removed the flagged default `urlopen` calls. |

Historical verification note: Bandit was not available in the isolated build environment for that follow-up, so its scan count was then unknown. The later Termux scan below supersedes that status and reports four findings. No `# nosec`, exclusion, or Bandit configuration exception was introduced.

## Explicit non-changes

- No changes to the general Agent or Monitor `ResearchItem` model contracts.
- No merger of the Research Agent and Research Monitor.
- The initial redirect-hardening stage did not add an XML dependency; the later defusedxml parser-hardening follow-up did add the runtime dependency documented above.
- No changes to unrelated memory policies or the three-state memory architecture as part of this XML hardening.

## Historical user-side verification addendum before defusedxml — 2026-12-25

A fresh Bandit 1.9.4 scan was executed by the user on the revised
candidate under Termux / Android / CPython 3.13.13.

Historical findings at that stage:

| Finding | Severity | Confidence | Count |
|---|---|---|---:|
| B405 — ElementTree import | LOW | HIGH | 2 |
| B314 — ElementTree.fromstring | MEDIUM | HIGH | 2 |
| B310 | — | — | 0 |

Total: 4 findings. No `nosec` suppression or Bandit exclusion was used.

The earlier statement that a fresh post-change Bandit count was unknown
is superseded by this scan.

Additional full-path regression tests now cover both adapters:
- Excessive nesting is rejected before ElementTree tree construction.
- DTD/external entity declarations are rejected.
- Malformed XML is rejected through the Agent's controlled error path.

The XML limits test module reports 9 passing tests. The full suite
reports 433 passed, 1 skipped, and 0 failed.

These tests and controls reduce exposure but do not eliminate the
standard-library XML parser risk. B405 and B314 were open findings at that historical stage.
No claim of complete XML security is made.

## Historical API-review verification addendum before defusedxml — 2026-12-25

After the API review patch, the full test suite was rerun on
Android / Termux / CPython 3.13.13:

- 462 passed, 1 skipped, 0 failed.
- Duration: 48.16 seconds.
- Ruff: passed with no findings.
- ty: passed with no diagnostics.
- Bandit 1.9.4: 4 findings.

Current Bandit results:

| Finding | Severity | Confidence | Count |
|---|---|---|---:|
| B405 — ElementTree import | LOW | HIGH | 2 |
| B314 — ElementTree.fromstring | MEDIUM | HIGH | 2 |
| B310 | — | — | 0 |

At that historical stage, findings were present in:
- `src/optic_research_agent/arxiv.py`
- `src/optic_research_monitor/arxiv.py`

No `nosec` suppression or Bandit exclusion was introduced.
The existing Expat preflight, response-size limit, DTD/entity rejection,
depth limit and element-count limit remain defense-in-depth controls.
They do not establish complete XML parser security.

The latest full-suite result supersedes the earlier 433-pass result
for current verification purposes. Historical results remain preserved.

The XML findings were open review items at that historical stage. No claim of complete XML
security is made. The v0.6.5 release status remains Candidate, not Stable.


## Historical URL provenance candidate verification before defusedxml — 2026-12-25

The latest user-executed full test run on Android / Termux /
CPython 3.13.13 reports:

- 480 passed, 1 skipped, 0 failed.
- Duration: 49.09 seconds.
- Ruff: passed with no findings.
- ty: passed with no diagnostics.

The Bandit 1.9.4 scan at that historical stage reported four findings:

| Finding | Severity | Confidence | Count |
|---|---|---|---:|
| B405 — ElementTree import | LOW | HIGH | 2 |
| B314 — ElementTree.fromstring | MEDIUM | HIGH | 2 |
| B310 | — | — | 0 |

The scan reports zero HIGH-severity findings, `nosec: 0`, and no
skipped tests. At that historical stage, findings were present in the Research Agent and Research Monitor arXiv adapters.

The XML controls documented above were defense-in-depth measures at that historical stage. The four Bandit findings were not suppressed and were open review items at that time.
The latest 480-pass result supersedes the earlier 462-pass result
for current functional validation.

Release status remains **v0.6.5 Candidate — not Stable**.


## Final defusedxml security review — 2026-12-25

The latest user-executed checks on Android / Termux / CPython 3.13.13 report:

- Full test suite: 493 passed, 1 skipped, 0 failed.
- Focused XML, arXiv security, and arXiv adapter tests: 70 passed.
- Ruff: no findings.
- ty: no diagnostics.
- Bandit 1.9.4: no issues identified; 6,743 lines scanned.
- No `nosec` annotations, Bandit exclusions, or disabled findings.

The earlier B405 and B314 results describe earlier source revisions using
the standard-library ElementTree parser. They are historical findings,
not findings in the current source tree. The latest Bandit scan reports
zero LOW, MEDIUM, and HIGH findings.

The current implementation uses defusedxml with explicit DTD/entity/
external-entity prohibitions, alongside the retained Expat preflight,
5 MB response cap, UTF-8 validation, 64-level depth ceiling,
50,000-element ceiling, and redirect prohibition.

A clean Bandit result does not establish complete parser security.
The defense-in-depth controls and residual limitations described above
remain relevant.

The release remains **v0.6.5 Candidate — not Stable**. This security
review is not release approval.
