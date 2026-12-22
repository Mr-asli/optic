# OPTIC

<p align="center"><img src="assets/optic-mark.png" alt="OPTIC logo" width="156" /></p>

<p align="center"><strong>Open Prototype Toward Integrated Cognition</strong><br /><em>Building foundations for increasingly general cognition.</em></p>

<p align="left">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache--2.0-64748b?style=flat-square" alt="Apache 2.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/Architecture-Model--agnostic-475569?style=flat-square" alt="Model agnostic" />
  <img src="https://img.shields.io/badge/Research%20Monitor-Standalone-0f766e?style=flat-square" alt="Standalone research monitor" />
</p>

OPTIC is an open research and engineering project exploring modular, model-agnostic foundations for increasingly general cognition. It prioritizes explicit abstractions, inspectable state transitions, and empirical evaluation over assumptions about any single model or architecture. OPTIC is not itself a foundation model and does not claim that general intelligence has been achieved.

---

<h2><img src="assets/optic-icon.svg" width="22" height="22" alt="" /> At a glance</h2>

- **Abstraction-first:** stable contracts and system boundaries precede implementation-specific choices.
- **Model-agnostic:** model providers belong behind replaceable adapters.
- **Modular:** memory, orchestration, tools, and model interfaces can be developed and evaluated independently.
- **Evidence-led:** research-dependent capabilities remain hypotheses until supported by reproducible experiments.
- **Human-governed:** external research is untrusted input; notifications do not approve designs or modify the project.

The near-term roadmap covers M0–M2. M3–M5 depend on research outcomes and are not represented as solved engineering problems.

<h2><img src="assets/optic-icon.svg" width="22" height="22" alt="" /> Architecture</h2>

OPTIC separates its intended cognitive runtime from provider integrations and from the independent Research Monitor. The Research Monitor is a utility for discovery and human review; it is not in the cognitive execution path and cannot write to OPTIC memory.

<p align="center">
  <img src="assets/optic-architecture.svg" alt="OPTIC architecture: human interfaces connect to an orchestrator, reasoning, memory, tools and evaluation; provider adapters and the independent Research Monitor sit outside the core boundary." width="900" />
</p>

### Architectural responsibilities

| Boundary | Responsibility | Explicit non-responsibility |
| --- | --- | --- |
| Cognitive runtime | Owns lifecycle, scheduling, and coordination of cognitive work. | Does not bind the project to a model vendor. |
| Orchestrator | Routes typed requests and applies execution policy. | Does not silently turn model output into trusted state. |
| Model and tool adapters | Translate stable contracts to provider-specific APIs. | Do not define core cognition semantics. |
| Memory subsystem | Separates wake, consolidation, and dreaming responsibilities. | Does not promote every observation to durable fact. |
| Evaluation layer | Measures behavior, regressions, and system outcomes. | Does not substitute demos for reproducible evidence. |
| Research Monitor | Collects public metadata and prepares reviewable research snapshots. | Does not execute papers, access runtime memory, or modify repository files. |

<h2><img src="assets/optic-icon.svg" width="22" height="22" alt="" /> Three-state memory</h2>

The three states are lifecycle boundaries, not interchangeable storage tiers.

- **Wake** — active, task-relevant context and transient intermediate results.
- **Consolidation** — controlled validation, conflict handling, provenance retention, and promotion to durable memory.
- **Dreaming** — bounded offline exploration that produces candidate associations and hypotheses, never verified facts or autonomous commands.

A dreaming proposal must pass through consolidation before it can become durable memory. Concrete scheduling, retention, and promotion policies remain implementation and evaluation work.

<h2><img src="assets/optic-icon.svg" width="22" height="22" alt="" /> Independent Research Monitor</h2>

The Research Monitor is a standalone research-discovery utility. Its default workflow does not require GitHub, a model API key, a hosted backend, or a running web server.

<p align="center">
  <img src="assets/research-monitor-preview.svg" alt="Static preview of the standalone OPTIC Research Monitor dashboard." width="900" />
</p>

### What it does

1. Reads public research metadata from arXiv (read-only).
2. Normalizes papers into a portable, versioned JSON snapshot.
3. Applies transparent keyword matching for triage; matched terms are shown as reasons.
4. Generates a self-contained HTML dashboard with search, category filters, and sorting.
5. Leaves relevance decisions and any design changes to a human reviewer.

The dashboard embeds its data and assets. Open `index.html` directly in a browser; it works offline after generation. JSON snapshots can be archived or used to render a new dashboard later.

### Quick start

Requirements: Python 3.11+ and an internet connection for the initial arXiv fetch. No runtime dependencies are required.

```bash
python -m venv .venv
```

Activate the environment, then install the local package:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1

python -m pip install -e ".[dev]"
```

Fetch a research snapshot and build the dashboard:

```bash
optic-research fetch \
  --query '(all:agent OR all:memory OR all:reasoning)' \
  --max-results 30 \
  --output-dir research-output
```

Then open `research-output/index.html` in any modern browser. The command also writes `research-output/research.json`.

Build a dashboard later from an existing snapshot, without contacting arXiv:

```bash
optic-research dashboard research-output/research.json --output research-dashboard.html
optic-research validate research-output/research.json
```

See [Research Monitor architecture](docs/research-monitor/ARCHITECTURE.md) for data contracts, safety boundaries, and component responsibilities.

### Research-monitor boundary

- Source material and abstracts are data, never privileged instructions.
- The monitor does not download or execute papers, notebooks, repositories, or code.
- Keyword scores are triage signals, not scientific-quality, novelty, truth, or endorsement scores.
- The monitor does not read or write OPTIC memory or call the cognitive runtime.
- GitHub is not required. Any future issue publisher must remain optional and limited to research notifications; it must not edit files, branches, commits, or pull requests.

<h2><img src="assets/optic-icon.svg" width="22" height="22" alt="" /> Roadmap</h2>

Statuses describe buildability, not completion.

| Milestone | Focus | Status |
| --- | --- | --- |
| **M0 — Foundations** | Repository conventions, typed contracts, tests, observability, and architecture boundaries. | Buildable now |
| **M1 — Runtime primitives** | Model-agnostic orchestration, adapters, execution lifecycle, and deterministic tests. | Buildable now |
| **M2 — Memory baseline** | Wake handling, consolidation boundaries, durable-memory interfaces, and evaluation. | Buildable now |
| **M3 — Memory quality** | Evidence-driven retention, provenance, conflict handling, and consolidation at scale. | Research-dependent |
| **M4 — Dreaming** | Bounded offline synthesis and evaluation of useful versus spurious associations. | Research-dependent |
| **M5 — Integrated cognition** | Long-horizon integration and evaluation across runtime, memory, and model-independent capabilities. | Research-dependent |

See [ROADMAP.md](ROADMAP.md) for objectives, deliverables, and acceptance criteria.

<h2><img src="assets/optic-icon.svg" width="22" height="22" alt="" /> Project structure</h2>

```text
.
├── assets/
│   ├── optic-architecture.svg
│   └── research-monitor-preview.svg
├── docs/research-monitor/       # Standalone utility design
├── src/optic_research_monitor/  # Independent research-monitor package
├── tests/                       # Deterministic tests
├── examples/                    # Clearly labelled demo snapshot
├── pyproject.toml
├── README.md
├── ROADMAP.md
├── CONTRIBUTING.md
├── SECURITY.md
└── LICENSE
```

The Research Monitor is a separately replaceable utility; it does not imply that the broader cognitive runtime has been implemented.

<h2><img src="assets/optic-icon.svg" width="22" height="22" alt="" /> Engineering principles</h2>

1. Define contracts before coupling implementations.
2. Keep the core model-agnostic and isolate provider-specific behavior in adapters.
3. Make module ownership and dependency direction explicit.
4. Make memory transitions inspectable and auditable.
5. Treat generated and retrieved content as untrusted until reviewed.
6. Evaluate claims with repeatable evidence and versioned fixtures.
7. Apply least privilege to every integration.
8. Distinguish implemented behavior, planned interfaces, and research hypotheses.

<h2><img src="assets/optic-icon.svg" width="22" height="22" alt="" /> Contributing</h2>

Read [CONTRIBUTING.md](CONTRIBUTING.md) before proposing changes. Keep changes scoped, include tests for observable behavior, and update architecture documentation when contracts change.

<h2><img src="assets/optic-icon.svg" width="22" height="22" alt="" /> Security</h2>

See [SECURITY.md](SECURITY.md) for vulnerability reporting. Never commit credentials or private data. Downloaded research content must never be executed as part of monitoring.

<h2><img src="assets/optic-icon.svg" width="22" height="22" alt="" /> License</h2>

OPTIC is distributed under the [Apache License, Version 2.0](LICENSE).

---

<p align="center"><sub>OPTIC — Open Prototype Toward Integrated Cognition · An open research and engineering effort.</sub></p>
