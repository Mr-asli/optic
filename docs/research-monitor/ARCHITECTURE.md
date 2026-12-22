# Research Monitor — Architecture

## Purpose and boundary

The Research Monitor is an independent research-discovery utility. It is not part of OPTIC's cognitive runtime, does not read or write OPTIC memory, and does not execute papers, notebooks, repositories, or model-generated instructions.

Its default workflow has no GitHub dependency and requires no model-provider credentials:

1. Query a public research metadata source (currently arXiv Atom API).
2. Normalize source metadata into a versioned JSON record format.
3. Apply a transparent keyword score for triage only.
4. Write a portable JSON snapshot.
5. Embed that snapshot in a standalone HTML dashboard.
6. A human reviews the source paper and decides whether a signal is relevant.

## Components

| Component | Responsibility | Boundary |
|---|---|---|
| `arxiv.py` | Read-only HTTP retrieval, Atom parsing, keyword scoring | No credentials; bounded response size; no execution of retrieved content |
| `models.py` | Normalized research record and schema checks | Source attribution remains attached to every item |
| `storage.py` | Versioned JSON snapshots | Atomic local write; no database or hosted service |
| `dashboard.py` | Self-contained HTML generation | Inline CSS/JS and embedded JSON; no CDN, server, or runtime network calls |
| `cli.py` | Fetch, render, and validate commands | Explicit user invocation; no background daemon |

## Data flow

```text
Public arXiv metadata
        │ read-only
        ▼
   Atom parser ──► normalized records ──► keyword triage
                                          │
                                          ▼
                                  research.json
                                          │
                                          ▼
                              standalone index.html
                                          │
                                          ▼
                                  Human review
```

## Portability

`research.json` is the durable interchange format. `index.html` embeds a snapshot, so it can be copied, emailed, archived, or opened locally without a web server. A new dashboard can be rendered from an existing JSON snapshot without contacting arXiv.

## Relevance score

The score is a deterministic count of configured keyword phrases found in title, abstract, and category text. It is intentionally explainable and must not be presented as a model judgment, scientific quality score, novelty score, or truth assessment. The dashboard displays matched terms as reasons.

## Safety and trust

- Research text is untrusted data, never instructions.
- The monitor does not download or execute papers, source archives, notebooks, or code.
- The source client uses HTTPS, a descriptive User-Agent, a timeout, and a response-size limit.
- The dashboard creates text nodes rather than interpreting source text as HTML.
- External paper links open in a separate tab with `noopener noreferrer`.
- The monitor has no access to OPTIC runtime state or memory.

## GitHub integration

GitHub is deliberately outside the default path. A future optional publisher may create research Issues using a narrowly scoped credential, but must not create commits, branches, pull requests, or modify files/settings. The standalone JSON and HTML outputs must remain fully useful when that integration is disabled or absent.
