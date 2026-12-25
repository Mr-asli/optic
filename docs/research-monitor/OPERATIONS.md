# Research Monitor Operations

## Scheduled operation

`.github/workflows/research-monitor.yml` runs daily at 06:17 UTC and supports manual dispatch. GitHub scheduled workflows can be delayed by platform load; this is not a real-time alerting service.

The workflow:

1. Checks out the repository with read-only contents permission.
2. Installs the project.
3. Fetches bounded metadata from arXiv and Crossref in separate output directories.
4. Validates the resulting snapshot.
5. Archives both JSON snapshots and offline dashboards as a 30-day workflow artifact.
6. Publishes up to the configured number of high-triage Issues.

## Configuration

Edit `config/research.toml` to adjust the source default, arXiv query, Crossref bibliographic query, maximum records, phrase list, minimum issue score, issue cap, and request timeout. Changes should be reviewed like code because broad queries and low thresholds can create notification noise.

## Manual local run

```bash
python -m pip install -e .
optic-research fetch --source arxiv --config config/research.toml --output-dir research-output/arxiv
optic-research fetch --source crossref --config config/research.toml --output-dir research-output/crossref
optic-research validate research-output/arxiv/research.json
optic-research dashboard research-output/arxiv/research.json --output research-output/arxiv/review.html
```

To publish locally, set `GITHUB_TOKEN` or `OPTIC_RESEARCH_GITHUB_TOKEN` in the environment and run:

```bash
optic-research publish research-output/arxiv/research.json --repository OWNER/REPOSITORY --config config/research.toml
```

Never place the token in command-line arguments, TOML, JSON, or a committed file. Use a fine-grained token with Issues write only.

## Triage interpretation

A high score means several configured phrases were found. It does not mean the paper is high quality or directly useful. Review the paper's methods, evidence, limitations, and relation to a specific OPTIC milestone before proposing changes.

## Failure handling

Network errors, malformed XML, oversized responses, invalid snapshots, and GitHub API failures cause a non-zero command exit. The workflow run logs should be reviewed. GitHub notifications are delivered according to each maintainer’s repository watch and notification settings; the workflow itself does not send SMS, email, or push notifications outside GitHub. The monitor does not silently treat failed retrieval as an empty successful result.

## OPTIC 0.5.0 source and change-history operations

The `fetch` command accepts `arxiv`, `crossref`, `openalex`, and `semantic-scholar`. For Crossref/OpenAlex/Semantic Scholar, requests use the shared bounded read-only transport in `optic_research_common`. Set `OPENALEX_API_KEY`, `OPENALEX_MAILTO`, or `SEMANTIC_SCHOLAR_API_KEY` only when the corresponding provider requires them. Credentials are read from the process environment and are not written into the research snapshot.

Each output directory receives `research.json`, an offline `index.html` dashboard where enabled, `changes.json`, and by default `monitor-state.sqlite3`. To keep history outside a disposable output directory, pass `--state-database /secure/path/monitor.sqlite3`. Use `--disable-tracking` only for a deliberate one-shot fetch. The database is durable state; back it up and restrict filesystem permissions. Its SQLite schema is versioned and unknown versions are rejected rather than overwritten.

For scheduled workflows, restore and save the SQLite tracker between runs. The repository workflow uses an Actions cache with a unique run key and a restore prefix. **The cache is an optimization, not permanent storage or a retention guarantee.** Snapshots and dashboards are uploaded as 30-day run artifacts. Preserve them outside Actions when long-term research history is required. The discovery job has read-only repository permission. A separate dependent publishing job receives `issues: write`, downloads the snapshots, validates them again, and only then creates deduplicated Issue notifications. If the artifact is missing or validation fails, publishing does not run.

No network provider is required for unit tests. Use `pytest` parser/contract tests for routine development. Validate live provider behavior separately in a controlled environment and record the provider date, response status and any rate limits encountered.
