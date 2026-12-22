# Research Monitor Architecture

## Purpose and trust boundary

The monitor is an independent read-only discovery utility. Each source response is capped at 5 MB; source fetches return at most 100 records, and snapshots are capped at 500 records and 20 MB. It is not part of the cognitive runtime and cannot read or write OPTIC memory. It never downloads or executes papers, notebooks, repositories, or source archives.

## Pipeline

```text
arXiv Atom API / Crossref Works API (HTTPS)
        |
        v
 bounded response + source-specific XML/JSON validation
        |
        v
 ArxivSource + CrossrefSource / ResearchSource contract
        |
        v
 normalized ResearchItem records
        |
        v
 transparent keyword triage
        |
        +----> versioned research.json
        |              |
        |              v
        |      self-contained index.html
        |
        +----> optional GitHub Issue publisher
                       |
                       v
                 human review
```

## Source adapter

`ResearchSource` is a protocol for replaceable read-only metadata adapters. `ArxivSource` and `CrossrefSource` are the bundled implementations. Each adapter must preserve canonical source attribution, use HTTPS where available, set a descriptive User-Agent, apply timeouts and response-size limits, and normalize errors.

## Scoring

The default score is the percentage of configured keyword phrases found in title, abstract, or category text. Each configured phrase contributes at most once. Matched terms are stored as reasons. This is transparent triage only; it does not measure scientific quality, novelty, correctness, usefulness, or AGI relevance.

## Snapshot contract

Schema version 1 stores generation time, source, query, count, and normalized records. Snapshots are capped at 500 records and 20 MB. The loader validates required fields, types, URL schemes, duplicate IDs, and count consistency. Writes are performed via a same-directory temporary file and atomic replacement.

## Dashboard

The dashboard embeds the snapshot and local CSS/JavaScript. It makes no runtime network requests and creates text nodes using `textContent`. URLs are validated as HTTP(S) before rendering. HTML-sensitive characters in embedded JSON are escaped.

## GitHub publisher

The publisher is optional. It creates Issues only, uses the GitHub API over HTTPS, validates `OWNER/REPOSITORY`, applies a per-run limit and score threshold, and checks for a stable signal marker before creating an Issue. The marker ignores arXiv version suffixes and uses stable DOI identifiers so routine metadata versions do not normally create duplicate notifications. Search indexing is eventually consistent, so deduplication is best-effort rather than a transactional guarantee.

The workflow token is limited to `contents: read` and `issues: write`. No file, branch, commit, pull request, setting, or memory write capability is granted.
