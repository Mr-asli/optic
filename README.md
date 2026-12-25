<p align="center"><img src="assets/branding/optic-logo.svg" alt="OPTIC vector chrome spiral-eye logo" width="760" /></p>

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

## <img src="assets/branding/optic-mark.svg" width="20" height="20" alt="" /> Vision

OPTIC is a long-horizon, open research and engineering project exploring modular foundations for increasingly general cognition. It is intentionally **abstract, model-agnostic, and extensible**: stable contracts and explicit subsystem boundaries should outlive any single model provider, storage engine, or implementation strategy.

OPTIC is not a foundation model and does not claim to be AGI. Software infrastructure can make experiments reproducible and components composable; it cannot, by itself, establish general intelligence. Progress must be demonstrated through measurable behavior, controlled comparisons, and documented limitations.

## What exists in this release

OPTIC v0.6.5 remains a validation candidate based on v0.6.4. The independent Research Agent and Research Monitor arXiv adapters reject HTTP redirects, validate Atom identifiers against supported legacy and modern arXiv forms, and accept alternate links only when they resolve to the same paper. Both adapters retain bounded response and XML structural limits and use defusedxml.ElementTree with DTD, entity, and external-entity processing prohibited. Research Agent URL canonicalization rejects raw whitespace and Unicode control characters before parsing; percent-encoded path data such as `%20` remains valid. The memory import path uses one explicit MemoryRecord decoder for JSON loading and legacy migration. Knowledge Store migration and recovery now verify that an existing current-version snapshot agrees with the current record's kind, payload, and digest; conflicting or missing snapshots fail closed rather than being silently accepted. Migration changes remain transactional. These fixes do not change Knowledge Store schema v3, public knowledge-record contracts, or the Wake/Consolidation/Dreaming architecture. The Research Agent and Research Monitor retain separate adapters, stores, and lifecycles. The release SHA-256 manifest contains 224 unique payload-file entries, excluding the manifest itself; all 224 entries were independently verified against the release working tree. OPTIC remains a research prototype; these controls improve input and persistence integrity but do not establish scientific correctness or general intelligence.

| Area | Implemented baseline | Not claimed |
|---|---|---|
| Core contracts | Deeply immutable JSON-compatible request, response and memory metadata | Complete formal cognitive semantics |
| Runtime and memory | SQLite-backed default runtime, retained JSON compatibility, non-destructive JSON-to-SQLite migration | Resumable execution checkpoints or automatic long-term learning |
| Model adapters | Deterministic mock, OpenAI-compatible adapter, native Ollama `/api/chat` adapter with timeouts, response bounds and model listing | Live compatibility with every Ollama deployment or every OpenAI-compatible endpoint |
| Bounded agent runtime | Strict actions, host allow-list, approval gates, bounded context/output and SQLite audit journal | Safe arbitrary-code execution, hard in-process tool cancellation or replayable recovery |
| Scientific knowledge | Typed Source, Document, Claim, Evidence, Hypothesis, Experiment, ExperimentResult, ScientificModel, Relationship and ResearchQuestion records; schema-3 SQLite with append-only commit audit context and Evidence pins to exact Claim/Document/Source versions | Automatic truth verification, calibrated evidence strength, or domain-independent scientific validation |
| Discovery engine | Eight-stage workflow with source-linked artifacts, safe mathematical syntax checks, experiment/result linking and audit reports | Autonomous scientific discovery, experimental execution or semantic paper comprehension |
| Scientific domains | Tested SI units and bounded computation primitives for neuroscience, physics, mathematics, electromagnetism, molecular biology and complexity | Full-scale scientific simulators or complete domain theories |
| Cognition | Observation intake, provenance-aware world facts, contradiction retention, rule-based inference, dependency planning, heuristic metacognition, feedback ledger and allow-listed operators | Human-like cognition, model training, consciousness or AGI |
| Constructive improvement | Baseline/candidate evaluation, repetition/generalization/robustness/security/compatibility gates, human-approved capability versioning and rollback references | Autonomous production self-modification or execution of untrusted generated code |
| Research Monitor | arXiv, Crossref, OpenAlex and Semantic Scholar metadata adapters, keyword triage, JSON/HTML snapshots, durable SQLite change history and optional Issue publishing | Scientific-quality assessment, full-text verification or code execution |
| Independent Research Agent | Its own search/assessment/store/review lifecycle over arXiv, Crossref, OpenAlex and Semantic Scholar; bounded agenda-cycle CLI and read-only scheduled arXiv workflow | Merged Monitor responsibilities, validated scientific reasoning, persistent cross-run review state in Actions, or repository mutation |
| Engineering | Automated tests, packaging, security boundaries, CI, architecture and subsystem documentation | Production qualification for every deployment or external provider |

External services remain optional and read-only at the research-source boundary. Automated tests validate parsers, contracts, failure paths and deterministic behavior; they do not prove that a live provider is reachable from every environment. The Ollama adapter is implemented, but a live Ollama server was not available in the build environment for an end-to-end model invocation. No AGI capability is claimed.

## <img src="assets/branding/optic-mark.svg" width="20" height="20" alt="" /> Architecture

<p align="center"><img src="assets/optic-architecture.svg" alt="OPTIC system boundaries and data flow" width="920" /></p>

The intended dependency direction is inward toward stable contracts:

- **Contracts** define provider-neutral requests, responses, task outcomes, memory records, and proposals.
- **Runtime** coordinates a task through an adapter without owning provider-specific details.
- **Adapters** translate provider APIs into the stable model contract. A deterministic mock, OpenAI-compatible adapter, and native Ollama adapter are included.
- **Wake** holds bounded transient context.
- **Consolidation** validates, deduplicates, preserves provenance, and persists explicitly supplied records.
- **Dreaming** creates candidate associations only. It cannot promote candidates to durable facts.
- **Evaluation** and tests measure observable behavior and regressions.
- **Scientific knowledge and discovery** are separate from source ingestion. Claims, evidence, hypotheses, experiments and results are versioned and retain provenance.
- **Research Monitor** and **Research Agent** keep independent task lifecycles and stores. They share only read-only source transport and normalized bibliography contracts through `optic_research_common`; the Agent does not import Monitor or Core.

See [Architecture overview](docs/architecture/OVERVIEW.md), [contracts](docs/architecture/CONTRACTS.md), [architecture decisions](docs/decisions/), and the [branding guide](assets/branding/README.md).

New subsystem guides: [scientific knowledge](docs/knowledge/SCHEMA.md), [discovery pipeline](docs/discovery/PIPELINE.md), [scientific domains](docs/science/DOMAINS.md), [cognitive baseline](docs/cognition/BASELINE.md), [controlled improvement](docs/improvement/WORKFLOW.md), and [Ollama adapter](docs/providers/OLLAMA.md).

## Three-state memory boundary

1. **Wake** — bounded, transient context for active work.
2. **Consolidation** — explicit validation, deduplication, provenance preservation, and persistence.
3. **Dreaming** — offline candidate generation. Outputs remain hypotheses and require human or separately validated evaluation before promotion.

These are distinct responsibilities, not interchangeable storage tiers. The included implementation is a deliberately small baseline; it does not claim human-equivalent memory or learning.

## Independent Research Intelligence

The Research Monitor is OPTIC's scheduled research radar and remains outside the cognitive runtime. The Research Agent performs project-scoped retrieval and evidence triage. Their workflows, stores, CLIs and responsibilities remain independent.

- Both can retrieve public metadata from arXiv, Crossref, OpenAlex and Semantic Scholar.
- Source transport is bounded by HTTPS host allow-lists, response-size caps, timeouts, transient retry limits and normalized errors.
- The Monitor applies explainable keyword triage, produces portable versioned JSON and an offline HTML dashboard, and records new/updated metadata in a SQLite change-history database. A local database remains persistent while its file is retained; the scheduled Actions workflow transfers state using a temporary Actions cache and uploads 30-day artifacts, not a permanent archive.
- The Agent stores candidates, transparent relevance assessments and human review decisions in its own SQLite database.
- The Monitor may create GitHub Issues only when explicitly configured; workflow permissions separate read-only discovery from notification publishing.
- Neither workflow downloads or executes papers, notebooks, repositories or retrieved code, and neither changes cognitive memory or source files.

Monitor relevance and Agent relevance are triage signals, not scientific-quality, novelty, truth or AGI-impact scores. Abstracts and metadata can be incomplete or incorrect. Human review is required before a finding influences design. See [Research Monitor architecture](docs/research-monitor/ARCHITECTURE.md), [operations](docs/research-monitor/OPERATIONS.md), and [Research Agent guide](docs/research-agent/USAGE.md).


## OPTIC Open Frontier

Open Frontier is the repository's global participation and research process, not a custom web platform or a second Core. It uses GitHub Issues, Discussions, and pull requests to connect researchers, engineers, domain experts, and documentation contributors.

- **Research Gateway:** questions, hypotheses, literature analyses, experiments, replications, and negative results.
- **Engineering Gateway:** defects, contracts, implementation, tests, security, and architecture.
- **Domain Expert Gateway:** assumptions, methods, measurement, validity conditions, and specialist review.
- **Documentation Gateway:** technical explanations, reproducibility, and contributor onboarding.

Research merit and Core integration suitability are independent decisions. A result may be validated within a stated scope and remain outside Core. Core stays the authoritative owner of scientific knowledge; Frontier retains participation and review history and links accepted records to their Core IDs. No duplicate scientific database, contributor leaderboard, or Frontier Lab is introduced in this release.

Start with the [Open Frontier charter](docs/frontier/CHARTER.md), [ownership boundaries](docs/frontier/BOUNDARIES.md), [lifecycle](docs/frontier/LIFECYCLE.md), [gateway guide](docs/frontier/GATEWAYS.md), and [four anchor Issue drafts](docs/frontier/ANCHOR-ISSUES.md). Maintainers must enable GitHub Discussions and choose categories in repository settings; those settings are not encoded in this source archive.

## <img src="assets/branding/optic-mark.svg" width="20" height="20" alt="" /> Quick start

Requirements: Python 3.11 or newer. The runtime primarily uses the Python standard library, with defusedxml>=0.7.1,<0.8 as its XML security dependency. Development tools are optional. The distribution is named `optic-research-monitor` for packaging continuity and contains four import packages: `optic_core`, `optic_research_common`, `optic_research_agent`, and `optic_research_monitor`.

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

The mock adapter is for tests and architecture development only. Provider selection is explicit. For native Ollama, set `OPTIC_MODEL_PROVIDER=ollama`, `OPTIC_MODEL_NAME`, and optionally `OPTIC_MODEL_BASE_URL` (default `http://127.0.0.1:11434`). The adapter uses the non-streaming native `/api/chat` contract, validates the response, bounds payload size and timeout, exposes model listing and returns normalized usage/timing metadata. HTTPS is required for remote Ollama endpoints; an Ollama Cloud key is sent only to `ollama.com`. For OpenAI-compatible services, select `OPTIC_MODEL_PROVIDER=openai-compatible`, provide `OPTIC_MODEL_BASE_URL`, and set `OPTIC_MODEL_API_KEY` as appropriate. Validate the selected provider in its real deployment before production use.

### Run the Research Monitor

```bash
optic-research fetch --source arxiv --config config/research.toml --output-dir research-output/arxiv
optic-research fetch --source crossref --config config/research.toml --output-dir research-output/crossref
optic-research fetch --source openalex --query "memory consolidation" --output-dir research-output/openalex
optic-research fetch --source semantic-scholar --query "memory consolidation" --output-dir research-output/semantic-scholar
optic-research validate research-output/arxiv/research.json
optic-research dashboard research-output/arxiv/research.json --output research-output/arxiv/review.html
```

Open each source folder’s `index.html` in a browser. The dashboard is self-contained and works offline. No model API key is required.

### Run the independent Research Agent

Create a project profile JSON file (see `examples/research-agent-profile.json`), then run:

```bash
optic-research-agent run --profile examples/research-agent-profile.json \
  --database research-agent.sqlite3 --source arxiv --query "memory consolidation and long-horizon reasoning"
# Or choose --source crossref, openalex, or semantic-scholar.
optic-research-agent list --database research-agent.sqlite3
optic-research-agent review --database research-agent.sqlite3 --item-id ARXIV_ID --status accepted \
  --reviewer "your-handle" --rationale "Reviewed the paper and recorded the limitations."

# Run a bounded cycle over the profile's open questions and research areas.
optic-research-agent cycle --profile examples/research-agent-profile.json \
  --database research-agent.sqlite3 --source arxiv --max-queries 10 --limit 20 \
  --output research-cycle.json
```

The agent plans additional queries from `open_questions` and `research_areas` through both `run_cycle()` and the `cycle` CLI. The scheduled `.github/workflows/research-agent.yml` is read-only and archives per-run candidate metadata plus the per-run SQLite database for 30 days; GitHub-hosted runners do not preserve review state automatically across runs. Its default scoring is transparent keyword overlap with deliberately low confidence. For stronger analysis, inject a separately evaluated `ResearchAnalyst`; the package does not depend on OPTIC Core or any model provider. It stores candidates only and requires explicit human review.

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
├── .github/                 # CI, scheduled research workflows, Frontier issue forms
├── assets/                  # Approved 3D mark, branding derivatives, diagrams
│   └── branding/            # Optimized icon, web, banner, and social-preview files
├── config/                  # Human-review research monitor configuration
├── docs/
│   ├── architecture/        # System boundaries and public contracts
│   ├── decisions/           # Architecture Decision Records (ADRs)
│   ├── cognition/           # Cognitive component baseline and limitations
│   ├── development/         # Testing, release, and validation evidence
│   ├── discovery/           # Eight-stage scientific discovery pipeline
│   ├── frontier/            # Open Frontier charter, boundaries, lifecycle and gateways
│   ├── improvement/         # Controlled capability-evaluation workflow
│   ├── knowledge/           # Scientific records, evidence, and provenance
│   ├── providers/           # Model-provider adapter contracts and Ollama
│   ├── research-agent/      # Independent research agent design and use
│   ├── research-monitor/    # Source, notification, and dashboard design
│   ├── science/             # Bounded foundations for six scientific domains
│   └── security/            # Threat model and trust boundaries
├── examples/                # Explicitly illustrative research snapshot/dashboard
├── src/
│   ├── optic_core/          # Runtime, memory, knowledge, discovery, science, cognition
│   ├── optic_research_common/ # Shared read-only source transport and normalized records
│   ├── optic_research_agent/ # Independent research agenda, assessment and review workflow
│   └── optic_research_monitor/ # Independent scheduled monitoring and change tracking
├── tests/                   # Deterministic unit and boundary tests
├── pyproject.toml
├── ROADMAP.md
└── SECURITY.md
```

## <img src="assets/branding/optic-mark.svg" width="20" height="20" alt="" /> Roadmap

- **M0 — Engineering foundations:** package, configuration, error boundaries, tests, CI, and documentation.
- **M1 — Model-agnostic interfaces:** request/response contracts, adapter protocol, mock adapter, and minimal orchestration.
- **M2 — Memory and orchestration:** bounded Wake, transactional persistence, lexical/hybrid retrieval, explicit consolidation, and candidate-only Dreaming.
- **M3 — Cognitive integration:** bounded plan/act/observe runtime; durable recovery, sandboxing, long-horizon reliability, and comparative evaluation remain open.
- **M4 — Adaptive cognition:** research-dependent persistence, adaptation, and longitudinal evaluation.
- **M5 — Generality evaluation:** cross-domain, transfer, and long-horizon evaluation; no assumed AGI outcome.

See [ROADMAP.md](ROADMAP.md), the [0.6.5 validation report](docs/development/VALIDATION-REPORT-0.6.5.md), [0.6.4 validation report](docs/development/VALIDATION-REPORT-0.6.4.md), [0.6.1 validation report](docs/development/VALIDATION-REPORT-0.6.1.md), and [0.6.0 validation report](docs/development/VALIDATION-REPORT-0.6.0.md), the [0.5.2 historical review](docs/development/FINAL-WHOLE-PROJECT-REVIEW-0.5.2.md), the [0.5.1 independent audit report](docs/audit/SECOND-PASS-AUDIT-0.5.1.md), the [file-by-file classification register](docs/audit/FILE-CLASSIFICATION-0.5.1.md), the [0.5.1 validation report](docs/development/VALIDATION-REPORT-0.5.1.md), the [0.5.0 validation report](docs/development/VALIDATION-REPORT-0.5.0.md), and the [0.4.0 baseline report](docs/development/VALIDATION-REPORT-0.4.0.md). A milestone is not complete because folders or code exist: it needs working behavior, tests, acceptance evidence, documented limitations, and reproducibility.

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
