# OPTIC 0.5.1 — Independent Second-Pass Validation Report

**Validation date:** 2026-12-24
**Release:** 0.5.1
**Baseline:** the previously generated `OPTIC-v0.5.0.zip`
**Scope:** clean extraction, source and architecture review, defect remediation, regression tests, branding verification, package build/install, documentation links, and replacement-archive verification.

## Executive result

The 0.5.1 patch is a corrective release justified by confirmed defects found during an independent second pass. The original 0.5.0 archive was verified and extracted into a clean working directory. No repository write, commit, tag, or push was performed.

The local test suite completed with **152 passed, 1 skipped**. The skipped test is the opt-in live Ollama integration test because `OPTIC_TEST_OLLAMA_URL` and a running Ollama service were not provided. The native Ollama adapter's deterministic request/response and failure-path tests ran; this does not establish that a local model can be reached in the deployment environment.

The wheel built successfully, was installed into a newly created virtual environment, all four public packages imported as version 0.5.1, both installed console entry points displayed help, and `pip check` in that clean environment reported no broken requirements. `compileall` succeeded. Ruff, Mypy and pip-audit were unavailable in the environment; attempts to obtain missing build/static-analysis tooling were blocked by DNS resolution failure. These checks are **not reported as passed**.

## Baseline and archive integrity

- Input archive: `OPTIC-v0.5.0.zip`.
- SHA-256 of input archive: `6e64519d266c353388503a06264fc83b45f406a8057394cbddc0cde8fa675d1b`.
- The input archive passed `zipfile.ZipFile.testzip()` and extracted successfully.
- The input archive contained 176 file entries. The logical source project contained 170 files; generated cache and `*.egg-info` artifacts accounted for the non-project entries and were excluded from the corrected release.
- All 113 relative file paths from the supplied v0.4.0 baseline remain present in the v0.5.0 expansion. The v0.5.0 expansion added 57 paths and removed none from that baseline.
- In this second pass, `config/research.toml` and `.env.example` were byte-identical to the v0.5.0 input. No user interests file was added, modified, or inferred.

## Confirmed defects and remediation

| Finding | Impact | Correction | Regression coverage |
|---|---|---|---|
| Discovery pipeline referenced `dataclasses.replace` without importing it on the status-history preservation path. | A valid pipeline persistence path could raise `NameError`. | Added the missing import and removed the stale local import. | Discovery regression verifies status history survives persistence. |
| Research Agent item metadata was only shallowly protected by a frozen dataclass. | Nested dictionaries/lists could be mutated by callers after construction. | Recursively freeze and detach JSON-compatible metadata; thaw only at the persistence boundary. | Nested mutation and caller-container detachment tests. |
| Shared source normalization omitted category, DOI and update metadata when creating Agent records. | Provenance and bibliographic detail were lost across the common transport boundary. | Preserve source metadata in the Agent record without importing Monitor behavior. | Source-to-Agent mapping tests. |
| GitHub Issue publisher transport followed HTTP redirects while sending a bearer credential. | A redirect could cross an intended trust boundary. | Require the official HTTPS API origin, reject redirects, bound inputs, and avoid returning remote response bodies in public errors. | Redirect rejection and endpoint-policy tests. |
| Evidence, experiment designs and experiment results could be replaced under an existing scientific record ID. | Previously reviewed scientific provenance could be silently rewritten. | Make these records immutable by identity; revised material must use new IDs. `Source` and `Document` remain mutable for compatibility. | Existing-ID immutability tests. |
| Knowledge record version counters did not preserve the previous payloads. | A version number did not provide recoverable version history. | Add an append-only `knowledge_record_versions` table and transactional schema 1 → 2 migration. | Baseline backfill, append-only snapshots and payload digest tests. |
| Research Agent review status overwrote the current value without an audit trail. | Reviewer, rationale and transition time were not recoverable. | Add append-only `research_review_events` and transactional schema 1 → 2 migration; legacy `set_status` calls remain supported with explicit defaults. | Event ordering, validation and schema migration tests. |
| Research Monitor accepted excessively large metadata fields and collections. | Untrusted source metadata could consume unnecessary memory/storage. | Add bounded field sizes and collection counts while detaching caller-owned containers. | Oversized field and collection-boundary tests. |
| JSON-memory import could resolve the source and SQLite destination to the same file. | A migration operation could target its own source. | Reject same-file source/destination paths before any write. | Same-path refusal and source-preservation test. |
| Scientific record parsing converted fields on the caller's mapping. | The parser had an unexpected mutation side effect. | Copy the input mapping before normalization. | Caller mapping unchanged test. |
| Main logo and icon derivatives used different approximate SVG geometries. | Branding did not faithfully preserve the approved reference. | Use the supplied reference image byte-for-byte as the main logo; derive the standalone mark by cropping the reference emblem and fitting it without geometric distortion. | Byte identity, geometry/crop, XML and asset-reference checks. |
| The logo raster contained WebP bytes but used a `.png` filename. | Some tools could reject or misinterpret the file. | Rename it to `.webp` and update all in-project references. | File-signature/format and broken-reference checks. |
| Generic validation pointer and Ollama guide used stale release wording. | Documentation could point to a superseded report or misstate the test environment. | Update the generic pointer and clarify that the adapter was introduced in 0.5.0 while live availability was not verified in this 0.5.1 audit. | Local Markdown link audit and content review. |

## Architecture and compatibility review

- The `optic_core`, `optic_research_agent`, `optic_research_common`, and `optic_research_monitor` package boundaries remain distinct.
- Research Agent continues to own project-scoped retrieval, relevance assessment, storage and human review. Research Monitor continues to own scheduled source monitoring, snapshots, change tracking, dashboard output and optional notification publishing. Common HTTP/source normalization is infrastructure only; it does not merge workflows or stores.
- Memory remains organized as Wake → Consolidation → Dreaming. Wake is transient working context; Consolidation owns explicit validation and persistence; Dreaming emits unverified candidates and does not promote trusted facts.
- JSON memory compatibility remains available. The SQLite runtime path is preserved, and migration is non-destructive; source JSON files are not removed.
- Evidence/experiment immutability is scoped to identity-bearing scientific records. Mutable Source/Document update behavior is retained for compatibility.
- `config/research.toml` and `.env.example` were not changed in this audit.
- No files from the v0.4.0 baseline were removed by the 0.5.0 expansion. The 0.5.1 logo filename correction removes only the incorrectly suffixed path `assets/branding/optic-logo-3d.png`; its exact same bytes are delivered at `assets/branding/optic-logo-3d.webp` and all repository references were updated.

## Tests and checks

| Check | Result | Notes |
|---|---|---|
| `python -m pytest -q` | **152 passed, 1 skipped** | Skip: opt-in live Ollama URL/service unavailable. |
| `python -m compileall -q src tests` | Passed | Python 3.13.5. |
| `python -m pip wheel . --no-deps --no-build-isolation` | Passed | Built `optic_research_monitor-0.5.1-py3-none-any.whl` (130,651 bytes). |
| Wheel installation in a new virtual environment | Passed | Installed with `--no-deps`; runtime dependencies are empty. |
| Imports of all four packages | Passed | All reported version `0.5.1`. |
| Installed `optic-research --help` | Passed | Console entry point resolved. |
| Installed `optic-research-agent --help` | Passed | Console entry point resolved. |
| `pip check` in clean virtual environment | Passed | No broken requirements. |
| `pip check` in shared host environment | Environment conflict | Pre-existing `moviepy 2.2.1` requires `Pillow<12`, while host has `Pillow 12.3.0`; this is not a dependency of OPTIC. |
| Ruff | Not run | Executable/package unavailable; package acquisition failed with DNS resolution error. |
| Mypy | Not run | Executable/package unavailable; package acquisition failed with DNS resolution error. |
| pip-audit | Not run | Executable/package unavailable; package acquisition failed with DNS resolution error. |
| Python 3.11 and 3.12 matrix | Not run locally | CI configuration declares 3.11–3.13; this environment provided Python 3.13.5 only. |
| Live Ollama | Skipped / not verified | No `OPTIC_TEST_OLLAMA_URL` or running server supplied. |
| Live arXiv/Crossref/OpenAlex/Semantic Scholar | Not verified | Deterministic parser/protocol tests ran; outbound DNS was unavailable. |
| GitHub issue publishing | Not live-tested | Mocked transport/policy tests ran; no token or remote issue creation used. |

The wheel SHA-256 from the successful build was `f9e8baec7479087a1a147e5b5a6653a70b686e6d9cb66f38e24031a83444cc31`.

## Branding verification

- The approved reference image was present in the audit environment.
- `assets/branding/optic-logo-3d.webp` is byte-for-byte identical to the supplied reference image. Its file signature is WebP; the filename now matches the data.
- The standalone icon files are crops of the actual emblem area from the same reference. The crop excludes the wordmark but does not redraw, mirror, skew or alter the symbol geometry.
- `logo.svg`, `optic-icon.svg` and `favicon.svg` all reference the same `optic-mark-512.png` source. The SVG files are resolution-independent wrappers around a raster reference crop, not a purported vector reconstruction.
- `banner.svg` references the full main logo with `preserveAspectRatio="xMidYMid meet"`; it does not stretch the image.
- SVG XML parsed successfully, and all local raster references resolved.
- Raster dimensions and formats were inspected: main reference 1536×1024 WebP; mark 512×512 PNG; compact mark 64×64 PNG; banner 1600×900 PNG; social preview 1280×640 PNG; root mark 1024×1024 PNG.
- The black-canvas mark remains legible on dark and light page backgrounds as a contained black tile; it is not an adaptive transparent-background logo.

## Security and data safety

- A targeted scan found no matches for common GitHub, OpenAI-style or AWS key patterns in project text/config files. This is a pattern scan, not a formal secret scanner.
- No `.env` secret file is included; `.env.example` is retained unchanged.
- The release contains no Python bytecode, pytest caches, local `*.egg-info`, or wheel build output.
- Remote scholarly responses remain untrusted data and are not executed. The research transport is bounded and hostname-restricted.
- GitHub publishing rejects redirects and restricts the configured endpoint to the official HTTPS API origin.
- Database migrations preserve current records and do not delete source files. Schema 1 cannot provide historical record versions or human-review events that were never recorded before 0.5.1; migrations record only the current baseline snapshot and future events.

## Known limitations and residual risks

1. Live Ollama and live external research providers were not reachable in this environment.
2. Ruff, Mypy and pip-audit remain unverified due unavailable packages and DNS failure.
3. Cross-version Python 3.11/3.12 execution was not run locally; CI declares those versions.
4. Scientific status review must be coordinated through a single review writer when evidence is concurrently ingested by independent processes; no global distributed review lock is provided.
5. The event/version tables are append-only by application contract, not cryptographically immutable against a database administrator who can rewrite SQLite files.
6. The system does not provide database encryption-at-rest, multi-host database replication, arbitrary tool-handler sandboxing, hard cancellation of in-process tools, or signed evaluation attestations.
7. Numerical domain functions are bounded foundations, not comprehensive scientific simulators. Discovery outputs are candidate artifacts and do not constitute autonomous scientific discoveries.

## Release assessment

**Ready for independent user review:** Yes, with the limitations above.
**Ready for GitHub publication:** Not yet recommended until Ruff, Mypy, pip-audit and the declared Python-version CI matrix have run in a network-enabled CI environment, and maintainers have reviewed the complete archive. No GitHub repository changes were made by this audit.
