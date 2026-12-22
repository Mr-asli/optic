<p align="center"><img src="assets/optic-mark.png" alt="OPTIC three-dimensional silver eye emblem" width="180" /></p>

<h1 align="center">OPTIC</h1>
<p align="center"><strong>Open Prototype Toward Integrated Cognition</strong><br />An abstraction-first research and engineering program toward increasingly general cognition.</p>

<p align="center">
  <a href=".github/workflows/ci.yml"><img src="https://github.com/Mr-asli/optic/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache--2.0-64748b?style=flat-square" alt="Apache 2.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/Architecture-Model--agnostic-475569?style=flat-square" alt="Model agnostic" />
  <img src="https://img.shields.io/badge/Research-Independent%20agent-0f766e?style=flat-square" alt="Independent research agent" />
</p>

---

## Vision

OPTIC is a long-horizon, open research and engineering project exploring modular foundations for increasingly general cognition. It is intentionally **abstract, model-agnostic, and extensible**: stable contracts and explicit subsystem boundaries should outlive any single model provider, storage engine, or implementation strategy.

OPTIC is not a foundation model and does not claim to be AGI. Software infrastructure can make experiments reproducible and components composable; it cannot, by itself, establish general intelligence. Progress must be demonstrated through measurable behavior, controlled comparisons, and documented limitations.

## What exists in this release

This repository contains working engineering foundations and bounded experiments, not a completed cognitive architecture:

| Area | Implemented baseline | Not claimed |
|---|---|---|
| Core contracts | Typed task, model, result, memory, and proposal contracts | A complete cognitive theory |
| Runtime | Provider-neutral orchestrator, deterministic mock, optional OpenAI-compatible adapter | Universal provider compatibility or autonomous agency |
| Agent runtime (M3) | Bounded plan/act/observe loop, strict action validation, allow-listed tools, approval gates, bounded failures, and optional append-only SQLite execution journal | General reasoning, automatic checkpoint/replay, safe arbitrary tool use, or autonomous agency |
| Memory retrieval (M2) | Lexical retrieval plus hybrid ranking through an injected embedding backend | Calibrated semantic understanding or a bundled embedding model |
| Durable memory (M2) | Atomic JSON compatibility store and transactional SQLite/WAL store with cross-process consolidation | Learned memory, semantic contradiction resolution, or automatic memory promotion |
| Wake memory | Bounded transient working context | Human-like working memory |
| Consolidation | Deduplicating, provenance-preserving JSON compatibility and transactional SQLite persistence | Learned semantic consolidation |
| Dreaming | Bounded tag-overlap candidate generation | Autonomous insight or verified knowledge |
| Evaluation | Deterministic phrase-presence smoke checks | A cognitive-capability or AGI benchmark |
| Research Monitor | arXiv and Crossref metadata retrieval, transparent keyword triage, JSON/HTML reports, optional GitHub Issue notifications | Scientific validation or autonomous project modification |
| Independent Research Agent | Standalone arXiv research workflow, project-question query planning, evidence triage, SQLite history, and human review | Validated scientific reasoning, full-text verification, code execution, or autonomous repository changes |
| Engineering | Tests, CI, packaging, security boundaries, and development documentation | Production readiness for every future milestone |

The baseline deliberately implements only behavior that can be tested honestly. The OpenAI-compatible adapter is optional and requires testing against the selected endpoint. Hybrid retrieval requires a host-supplied embedder; it does not download models. M2 has a stronger storage/retrieval baseline, while calibrated semantic memory remains open. M3 is a bounded synchronous agent runtime, not long-horizon autonomous cognition.

## Architecture

<p align="center"><img src="assets/optic-architecture.svg" alt="OPTIC system boundaries and data flow" width="920" /></p>

The intended dependency direction is inward toward stable contracts:

- **Contracts** define provider-neutral requests, responses, task outcomes, memory records, and proposals.
- **Runtime** coordinates a task through an adapter without owning provider-specific details.
- **Adapters** translate external model services into the stable model contract. A deterministic mock is included; no commercial provider is bundled.
- **Wake** holds bounded transient context.
- **Consolidation** validates, deduplicates, preserves provenance, and persists explicitly supplied records.
- **Dreaming** creates candidate associations only. It cannot promote candidates to durable facts.
- **Evaluation** and tests measure observable behavior and regressions.
- **Research Monitor** and **Research Agent** are independent utilities. Neither imports `optic_core`; the agent has its own project profile, source protocol, assessment workflow, and review database.

See [Architecture overview](docs/architecture/OVERVIEW.md), [contracts](docs/architecture/CONTRACTS.md), [architecture decisions](docs/decisions/), and the [branding guide](assets/branding/README.md).

## Three-state memory boundary

1. **Wake** — bounded, transient context for active work.
2. **Consolidation** — explicit validation, deduplication, provenance preservation, and persistence.
3. **Dreaming** — offline candidate generation. Outputs remain hypotheses and require human or separately validated evaluation before promotion.

These are distinct responsibilities, not interchangeable storage tiers. The included implementation is a deliberately small baseline; it does not claim human-equivalent memory or learning.

## Independent Research Intelligence

The Research Monitor is intended to be OPTIC's external research radar while remaining outside the cognitive runtime. It currently monitors scholarly metadata from arXiv and Crossref, not general news feeds or full-text publications.

- Retrieves public arXiv and Crossref metadata over HTTPS.
- Applies explainable phrase matching and shows matched terms.
- Produces portable, versioned JSON and a self-contained offline HTML dashboard.
- Can run daily through GitHub Actions and create deduplicated research Issues using the workflow token.
- Does not download or execute papers, repositories, notebooks, or code.
- Does not edit files, settings, branches, commits, pull requests, or cognitive memory.

**Important:** the Research Monitor keyword score and the standalone agent baseline are triage signals, not scientific-quality, novelty, truth, or AGI-impact scores. The agent can plan searches from project open questions, persist assessments, and record human decisions; it cannot edit source code or execute downloaded content. Human review is required before a finding influences design. See [Research Monitor architecture](docs/research-monitor/ARCHITECTURE.md), [operations](docs/research-monitor/OPERATIONS.md), and [Research Agent guide](docs/research-agent/USAGE.md).

## Quick start

Requirements: Python 3.11 or newer. The runtime package uses the Python standard library; development tools are optional.

```bash
python -m venv .venv
```

Activate the environment, then install:

```bash
# Termux (install Python first if needed)
# pkg install python

# Linux / macOS / Termux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1

python -m pip install -e ".[dev]"
```

Run the deterministic test suite and checks:

```bash
python -m pytest
ruff check src tests
ruff format src tests  # optional formatter
mypy src/optic_core
optic-research validate examples/research.json
optic-research-agent --help
```

### Use the cognitive baseline

```python
from optic_core.adapters import MockModelAdapter
from optic_core.contracts import TaskRequest
from optic_core.runtime import create_runtime

components = create_runtime(MockModelAdapter())
result = components.orchestrator.execute(
    TaskRequest(task_id="demo-1", prompt="Explain the purpose of OPTIC.")
)
print(result.status, result.response.content if result.response else result.error_message)
```

An optional `SQLiteAgentJournal` records bounded audit events without storing prompts, secrets, tool arguments, or tool output. It is an audit trail, not a resumable checkpoint system.

The mock adapter is for tests and architecture development only. An optional OpenAI-compatible adapter is available for compatible endpoints. It requires HTTPS for remote hosts, accepts `OPTIC_MODEL_API_KEY`, bounds timeout and response size, and normalizes provider failures. Validate exact endpoint compatibility before production use.

### Run the Research Monitor

```bash
optic-research fetch --source arxiv --config config/research.toml --output-dir research-output/arxiv
optic-research fetch --source crossref --config config/research.toml --output-dir research-output/crossref
optic-research validate research-output/arxiv/research.json
optic-research dashboard research-output/arxiv/research.json --output research-output/arxiv/review.html
```

Open each source folder’s `index.html` in a browser. The dashboard is self-contained and works offline. No model API key is required.

### Run the independent Research Agent

Create a project profile JSON file (see `examples/research-agent-profile.json`), then run:

```bash
optic-research-agent run --profile examples/research-agent-profile.json \
  --database research-agent.sqlite3 --query "memory consolidation and long-horizon reasoning"
optic-research-agent list --database research-agent.sqlite3
optic-research-agent review --database research-agent.sqlite3 --item-id ARXIV_ID --status accepted
```

The agent plans additional queries from `open_questions` and `research_areas` when invoked through its Python `run_cycle()` API. Its default scoring is transparent keyword overlap with deliberately low confidence. For stronger analysis, inject a separately evaluated `ResearchAnalyst`; the package does not depend on OPTIC Core or any model provider. It stores candidates only and requires explicit human review.

### Optional GitHub notifications

The scheduled workflow `.github/workflows/research-monitor.yml` runs daily and can be started manually from the Actions tab. It archives each run’s JSON snapshots and offline dashboards for 30 days, then uses the repository-provided `GITHUB_TOKEN` with only `contents: read` and `issues: write`. Review the workflow permissions before enabling it. For local publishing, set `GITHUB_TOKEN` or `OPTIC_RESEARCH_GITHUB_TOKEN` in the environment and run:

```bash
optic-research publish research-output/arxiv/research.json --repository OWNER/REPOSITORY
```

The publisher creates Issues only. It never changes source files, branches, commits, or pull requests. See [security policy](SECURITY.md).

## Configuration

- `config/research.toml` contains transparent search, scoring, and notification defaults.
- `.env.example` documents optional environment variable names; OPTIC does not automatically load `.env`.
- `OPTIC_DATA_DIR` is reserved for local runtime state. Keep local data and secrets out of Git.
- No provider credentials are required for tests or the mock runtime.

## Repository map

```text
.
├── .github/                 # CI, scheduled research workflow, issue/PR templates
├── assets/                  # Approved 3D mark, branding derivatives, diagrams
│   └── branding/            # Optimized icon, web, banner, and social-preview files
├── config/                  # Human-review research monitor configuration
├── docs/
│   ├── architecture/        # System boundaries and public contracts
│   ├── decisions/           # Architecture Decision Records (ADRs)
│   ├── development/         # Testing, release, and contributor operations
│   ├── research-monitor/    # Source, notification, and dashboard design
│   ├── research-agent/      # Independent research agent design and use
│   └── security/            # Threat model and trust boundaries
├── examples/                # Explicitly illustrative research snapshot/dashboard
├── src/
│   ├── optic_core/          # Contracts, runtime, adapters, memory baseline
│   └── optic_research_monitor/ # Independent read-only research utility
├── tests/                   # Deterministic unit and boundary tests
├── pyproject.toml
├── ROADMAP.md
└── SECURITY.md
```

## Roadmap

- **M0 — Engineering foundations:** package, configuration, error boundaries, tests, CI, and documentation.
- **M1 — Model-agnostic interfaces:** request/response contracts, adapter protocol, mock adapter, and minimal orchestration.
- **M2 — Memory and orchestration:** bounded Wake, transactional persistence, lexical/hybrid retrieval, explicit consolidation, and candidate-only Dreaming.
- **M3 — Cognitive integration:** bounded plan/act/observe runtime; durable recovery, sandboxing, long-horizon reliability, and comparative evaluation remain open.
- **M4 — Adaptive cognition:** research-dependent persistence, adaptation, and longitudinal evaluation.
- **M5 — Generality evaluation:** cross-domain, transfer, and long-horizon evaluation; no assumed AGI outcome.

See [ROADMAP.md](ROADMAP.md) and the [0.4.0 validation report](docs/development/VALIDATION-REPORT-0.4.0.md). A milestone is not complete because folders or code exist: it needs working behavior, tests, acceptance evidence, documented limitations, and reproducibility.

## Engineering principles

1. Analyze failure modes before implementation; design tests before relying on happy paths.
2. Preserve stable contracts and isolate provider-specific behavior.
3. Keep external research and model output untrusted until validated.
4. Make persistence atomic and provenance explicit.
5. Never silently promote a hypothesis to a fact.
6. Prefer deterministic tests and measurable acceptance criteria.
7. Do not claim a capability that has not been implemented and verified.
8. Preserve human approval for architecture changes and research adoption.

## Contributing and security

Read [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), and [Code of Conduct](CODE_OF_CONDUCT.md) before contributing. Security issues should not be filed publicly.

## License

OPTIC is distributed under the Apache License 2.0. See [LICENSE](LICENSE).


## Experimental bounded agent loop

The `optic_core.BoundedAgent` prototype composes a model adapter, optional
lexical or hybrid memory retrieval, and an explicit host-registered tool allow-list.
It is synchronous and bounded by a maximum step count and context/output sizes.
Tools default to requiring explicit host approval. No shell or arbitrary-code
tool is bundled.

Run the deterministic example with:

```bash
python examples/bounded_agent.py
```

See [M3 experiment notes](docs/architecture/M3-EXPERIMENT.md) and
[provider adapter notes](docs/architecture/PROVIDER-ADAPTER.md). This prototype
is not a claim that M3 is complete or that OPTIC demonstrates AGI.
