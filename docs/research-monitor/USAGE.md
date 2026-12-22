# Research Monitor Usage

## Requirements and installation

Python 3.11+ is required. Runtime dependencies use the Python standard library.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Fetch and review

```bash
optic-research fetch --source arxiv --config config/research.toml --output-dir research-output/arxiv
optic-research fetch --source crossref --config config/research.toml --output-dir research-output/crossref
optic-research validate research-output/arxiv/research.json
```

Each source output directory contains a portable `research.json` snapshot and a self-contained `index.html` dashboard. Open the HTML file directly in a modern browser; it does not require a local server or runtime network access.

## Render an archived snapshot

```bash
optic-research dashboard research-output/arxiv/research.json --output research-output/arxiv/review.html
```

This operation does not contact any research source.

## Configuration

`config/research.toml` controls the arXiv and Crossref queries, source default, maximum records, phrase list, request timeout, minimum Issue score, and maximum Issues per run. Command-line arguments override configuration values. Invalid values are rejected before the network request or publisher is called.

Select `--source arxiv` or `--source crossref`; the configured source defaults to arXiv. The Crossref adapter uses its bibliographic query syntax, while arXiv uses its fielded search syntax.

The phrase score is the percentage of configured phrases found in title, abstract, or category text. It is only a transparent triage mechanism. It is not a model judgment, scientific-quality score, novelty score, or truth assessment.

## Optional GitHub Issue notifications

The scheduled workflow runs daily and can be manually dispatched from GitHub Actions. For local use, provide a fine-grained GitHub token via `GITHUB_TOKEN` or `OPTIC_RESEARCH_GITHUB_TOKEN`, then run:

```bash
optic-research publish research-output/arxiv/research.json --repository OWNER/REPOSITORY --config config/research.toml
```

The token needs Issues write only. Never put a token in command-line arguments or a committed config file. The publisher creates deduplicated research Issues only; it cannot edit code or memory.

## Limits and responsible use

- The bundled sources are arXiv and Crossref metadata; other sources can be added behind `ResearchSource`.
- A fetch returns at most 100 records and has bounded time and response size.
- The monitor does not download full papers or execute external content.
- Titles, abstracts, and metadata are untrusted data.
- Human review is required before a research signal changes project design.
