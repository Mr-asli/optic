# Research Monitor Architecture

## Purpose and trust boundary

The Monitor is an independent, read-only discovery utility. It does not import `optic_core`, cannot access cognitive memory, and does not execute papers, notebooks, repositories or source archives. It owns scheduling-facing CLI behavior, transparent keyword triage, output snapshots, durable change history and optional GitHub Issue notifications.

## Pipeline

```text
arXiv Atom / Crossref REST / OpenAlex Works / Semantic Scholar Graph (HTTPS)
             |
             v
 common bounded transport for Crossref/OpenAlex/Semantic Scholar
 + source-specific arXiv parser
             |
             v
 normalized Monitor ResearchItem records
             |
             v
 transparent keyword triage
             |
     +-------+--------------------+
     |                            |
     v                            v
 versioned research.json     SQLite change tracker
     |                      new/updated/unchanged
     v                            |
 offline index.html                v
                             changes.json
     |
     +---------> optional Issue publisher (separate workflow job)
```

## Sources and shared infrastructure

The bundled source adapters are `ArxivSource`, `CrossrefSource`, `OpenAlexSource` and `SemanticScholarSource`. Crossref, OpenAlex and Semantic Scholar use `optic_research_common` for a fixed HTTPS host allow-list, response caps, timeouts, limited retry for transient status/network failures, normalized errors and normalized bibliography records. Redirects are not followed. The arXiv adapter retains its source-specific Atom parser. The Agent may consume the same common transport records, but it does not use this Monitor's triage, snapshots, state database or CLI.

Source API keys are optional and read from environment variables: `OPENALEX_API_KEY`, `OPENALEX_MAILTO`, and `SEMANTIC_SCHOLAR_API_KEY`. Crossref supports the optional `mailto` parameter. No API key is required for arXiv public metadata. Credentials are not stored in snapshots.

## Scoring

The default score is the percentage of configured keyword phrases found in title, abstract, or category text. Each configured phrase contributes at most once. Matched terms are stored as reasons. This is transparent triage only; it does not measure scientific quality, novelty, correctness, usefulness or AGI relevance.

## Change tracking

`ResearchChangeTracker` stores normalized record fingerprints in SQLite. A new record emits `new`, a changed record emits `updated` with field names and incremented version, and an unchanged record refreshes `last_seen` without adding a duplicate event. Duplicate IDs within a batch and source-identity changes are rejected. The database preserves first/last-seen timestamps and an append-only event history. Local runs default to `<output-dir>/monitor-state.sqlite3`; `--state-database` overrides it and `--disable-tracking` disables it explicitly.

The scheduled workflow restores/saves the state database through GitHub Actions cache. This cache is temporary and is not the authoritative permanent archive. Discovery runs with `contents: read`; Issue publishing runs in a separate dependent job with `issues: write`. The publisher revalidates the downloaded snapshots. Snapshots, change records and dashboards are archived as 30-day run artifacts; long-term retention requires an explicitly managed archive.

## Snapshot and dashboard

Snapshot schema version 1 stores generation time, source, query, count and normalized records. Snapshots are capped at 500 records and 20 MB. The loader validates required fields, types, URL schemes, duplicate IDs and count consistency. Writes use same-directory temporary files and atomic replacement. The dashboard embeds the snapshot and local CSS/JavaScript, makes no runtime network requests and uses `textContent` for data. URLs are validated as HTTP(S) before rendering.

## GitHub publisher

The optional publisher creates Issues only, uses the GitHub API over HTTPS, validates `OWNER/REPOSITORY`, applies per-run and score thresholds and checks stable signal markers. Search indexing is eventually consistent, so deduplication is best-effort rather than transactional. The discovery job does not receive Issue-write permission; publishing occurs in a separate job.

## Limits and non-claims

The Monitor does not fetch full-text papers, assess scientific validity, determine novelty, infer causality or execute research code. API metadata may be incomplete or delayed. Live provider connectivity depends on the network and API service; deterministic tests cover parsers and error paths but do not claim universal availability.
