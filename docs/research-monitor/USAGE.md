# Research Monitor — Usage

## Install

From the repository root, use Python 3.11 or newer:

```bash
python -m venv .venv
source .venv/bin/activate       # macOS / Linux
# .venv\\Scripts\\Activate.ps1 # Windows PowerShell
python -m pip install -e ".[dev]"
```

The runtime package uses only the Python standard library. `pytest` is installed only by the optional development extra.

## Fetch a snapshot

```bash
optic-research fetch \
  --query '(all:agent OR all:memory OR all:reasoning)' \
  --max-results 30 \
  --output-dir research-output
```

The command creates:

- `research-output/research.json` — versioned, portable data snapshot.
- `research-output/index.html` — standalone interactive dashboard.

Open `index.html` directly in a browser. No local web server is required. The dashboard remains usable offline because the data, CSS, and JavaScript are embedded.

## Render an existing snapshot

```bash
optic-research dashboard research-output/research.json --output review.html
optic-research validate research-output/research.json
```

These commands do not contact arXiv. They are useful for reviewing an archived snapshot or regenerating the dashboard on another machine.

## Search syntax

`--query` is passed to arXiv's `search_query` field. Use arXiv field prefixes such as `ti:`, `au:`, `abs:`, and `cat:` and boolean operators such as `AND`, `OR`, and `ANDNOT`. The monitor does not rewrite or infer the user's query.

## Relevance terms

The default keyword list is intentionally visible in `src/optic_research_monitor/cli.py`. Override it with `--keywords`:

```bash
optic-research fetch \
  --query 'cat:cs.AI AND all:memory' \
  --keywords 'memory consolidation' 'agent memory' 'continual learning'
```

A record's score is the percentage of configured phrases found in its title, abstract, or categories. It is a triage aid only. Inspect the displayed matched terms and verify each paper at its canonical source.

## Limits and responsible use

- One request retrieves at most 100 records.
- HTTP requests have a timeout and the response body is limited to 5 MB.
- The tool only reads public metadata; it does not download full papers or execute external content.
- Respect the source provider's usage policies and avoid frequent repeated requests.
- Treat abstracts, titles, and metadata as untrusted data.
