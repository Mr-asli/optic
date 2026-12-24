# OPTIC 0.5.1 — Final Deep Audit

## Scope and method

This audit treats `OPTIC-v0.5.0.zip` as the authoritative second-pass baseline. The archive was opened, tested for CRC errors, extracted to a new working directory and inventoried before corrective edits. Source files, public package boundaries, data stores, configuration, CI, tests, packaging metadata, documents and brand assets were then reviewed. The original v0.5.0 ZIP and supplied v0.4.0 baseline archive were not modified. No GitHub write action was performed.

The detailed validation evidence is in [the 0.5.1 validation report](../development/VALIDATION-REPORT-0.5.1.md). Every file in the release tree has an individual preservation/change classification in [the file classification register](FILE-CLASSIFICATION-0.5.1.md).

## Release decision

**Patch version 0.5.1 is justified.** The second pass found defects affecting a discovery code path, immutable-data contracts, research provenance, credential trust boundaries and scientific/reviewer history. It also found that the primary logo asset had an incorrect extension and that the previous logo variants did not share the exact reference geometry. These were corrected and covered with regression/asset checks.

The release is **ready for independent user review**. It is **not yet recommended for GitHub publication** until the unrun Ruff, Mypy and pip-audit checks plus the Python 3.11/3.12 CI matrix have completed in a network-enabled environment. A live Ollama deployment and live external research providers were not present and are not represented as tested.

## Architecture preservation

- `optic_core` continues to own the core runtime, memory lifecycle, provider contracts, knowledge store, discovery engine, scientific-domain primitives, cognition and controlled improvement components.
- `optic_research_agent` and `optic_research_monitor` remain separate packages with independent stores, commands and responsibilities. `optic_research_common` contains only bounded, read-only transport and normalized bibliography contracts.
- Memory lifecycle semantics remain Wake → Consolidation → Dreaming. Dreaming proposals remain provisional; consolidation remains the explicit persistence boundary.
- JSON memory support and existing configuration files are retained. The SQLite runtime default and non-destructive import path are not replaced by a destructive migration.
- No v0.4.0 baseline file path was removed in the v0.5.0 expansion. The only path removed by the 0.5.1 second pass is the primary-logo filename with a misleading `.png` suffix; the exact file bytes are delivered at the correct `.webp` path.

## Corrective changes

1. Fixed the discovery pipeline's missing `dataclasses.replace` import on the metadata/status-history persistence branch.
2. Recursively froze and detached Research Agent JSON metadata and made its persistence boundary serialize immutable mappings safely.
3. Preserved shared bibliographic source categories, DOI and update timestamps when constructing Agent records.
4. Restricted GitHub publishing to the official HTTPS API origin, disabled redirect following with bearer credentials, bounded inputs and reduced remote error detail exposure.
5. Made Evidence, Experiment and ExperimentResult immutable under an existing scientific record ID to protect provenance; callers use new IDs for revised records. Source/Document mutation remains supported for compatibility.
6. Added append-only scientific record-version snapshots, SHA-256 verification and a transactional schema 1 → 2 migration. Migration records only the current schema-1 payload as its baseline because older versions were not stored.
7. Added append-only Research Agent human-review events with prior/new status, reviewer, rationale and timestamp, plus transactional schema migration. Legacy calls remain accepted with documented defaults.
8. Bounded Research Monitor untrusted record field lengths and collection sizes.
9. Prevented JSON-memory import when source and SQLite destination resolve to the same file.
10. Prevented scientific model parsing from mutating the caller's mapping.
11. Replaced approximate logo geometry with the supplied reference image as the byte-identical primary wordmark; created the standalone mark by cropping the reference emblem and fitting it without stretching.
12. Corrected the primary raster filename from `.png` to `.webp` based on its actual image signature and updated all internal references.
13. Updated the generic validation report pointer and provider documentation to reflect the current patch and its actual live-test limitations.
14. Removed packaging/cache by-products from the release tree; no source or test was deleted to make the suite pass.

## File disposition summary

The final release inventory contains **173 files across 38 non-root directories**. File classification totals are **128 PRESERVE, 23 IMPROVE, 10 REFACTOR, 0 MERGE, 12 REPLACE, and 1 REMOVE**. See the complete file-by-file register. The audit uses all six requested classifications.

The total uncompressed size of the 173 release files is **2,143,432 bytes** (approximately 2.04 MiB).