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
