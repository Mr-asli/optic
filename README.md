<p align="center">
  <img src="assets/banner.svg" alt="OPTIC — Building foundations for increasingly general cognition" width="800" />
</p>

<p align="center">
  <img src="assets/logo.svg" alt="OPTIC aperture and three-state memory mark" width="104" />
</p>

<p align="center">
  <strong>Open Prototype Toward Integrated Cognition</strong><br />
  Building foundations for increasingly general cognition.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache--2.0-3C6E91?style=flat-square" alt="License: Apache 2.0" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11 or newer" />
  <img src="https://img.shields.io/badge/CodeQL-security%20analysis-5146A6?style=flat-square&logo=github" alt="CodeQL security analysis" />
  <img src="https://img.shields.io/badge/Dependabot-dependency%20updates-176B87?style=flat-square&logo=dependabot&logoColor=white" alt="Dependabot dependency updates" />
  <img src="https://img.shields.io/badge/GitHub-Discussions-46536B?style=flat-square&logo=github" alt="GitHub Discussions" />
</p>

OPTIC is an open research and engineering project for exploring modular, model-agnostic foundations for increasingly general cognition. It prioritizes explicit abstractions, inspectable state transitions, and empirical evaluation over assumptions about any single model or architecture.

---

## What is OPTIC?

**OPTIC (Open Prototype Toward Integrated Cognition)** is a public, open-source effort to investigate how cognitive capabilities can be composed from well-defined, replaceable systems. It is not itself a foundation model, and it makes no claim that general intelligence has been achieved.

The project starts with engineering foundations that can be built and evaluated today, then keeps more speculative capabilities behind explicit research gates. Its design is:

- **Abstraction-first:** stable contracts and system boundaries precede implementation-specific choices.
- **Model-agnostic:** model providers are integrated through adapters rather than embedded in core logic.
- **Modular:** memory, orchestration, tools, and model interfaces can be developed and evaluated independently.
- **Evidence-led:** research-dependent capabilities remain hypotheses until supported by reproducible experiments.

The near-term roadmap covers M0–M2. M3–M5 depend on research outcomes and are not represented as solved engineering problems.

## Architecture

OPTIC separates the cognitive runtime from provider integrations and from the independent research-monitoring utility. The core coordinates work through explicit interfaces; memory has three distinct operational states. The research monitor is deliberately outside the cognitive execution path.

```mermaid
flowchart TB
    Inputs["Inputs and observations"] -->|"normalized events"| Runtime["Model-agnostic runtime"]
    Runtime -->|"schedules work"| Orchestrator["Cognitive orchestrator"]
    Orchestrator -->|"invokes interface"| Adapter["Model and tool adapters"]
    Adapter -->|"provider request"| Provider["External model provider"]
    Provider -->|"model response"| Adapter
    Adapter -->|"typed result"| Orchestrator

    Orchestrator -->|"retrieves context"| Wake["Wake state"]
    Wake -->|"records candidate experience"| Consolidation["Consolidation state"]
    Consolidation -->|"commits validated memory"| Store["Durable memory store"]
    Store -->|"retrievable context"| Wake
    Store -->|"eligible material"| Dreaming["Dreaming state"]
    Dreaming -->|"proposes candidate associations"| Consolidation

    Arxiv["arXiv metadata and abstracts"] -->|"read-only polling"| Monitor["Research monitor"]
    Monitor -->|"notification only"| Issues["GitHub Issues"]
```

The diagram describes the intended system boundaries, not a claim that every component is implemented. The research monitor has no connection to the runtime, model adapters, or memory store.

### Architectural responsibilities

| Boundary | Responsibility | Explicit non-responsibility |
| --- | --- | --- |
| Cognitive runtime | Owns lifecycle, scheduling, and coordination of cognitive work. | Does not bind the project to a particular model vendor. |
| Orchestrator | Routes typed requests between capabilities and applies execution policy. | Does not silently turn model output into trusted state. |
| Model and tool adapters | Translate stable OPTIC contracts to provider- or tool-specific APIs. | Do not define core cognition semantics or own unrelated memory policy. |
| Memory subsystem | Manages transitions between wake, consolidation, and dreaming states. | Does not treat every observation or generated association as durable fact. |
| Durable memory store | Persists records with the metadata needed for retrieval and review. | Does not make promotion decisions independently of memory policy. |
| Evaluation layer | Measures component behavior, regressions, and system-level outcomes. | Does not substitute anecdotal demonstrations for reproducible evidence. |
| Research monitor | Reads public research metadata and creates narrowly scoped issue notifications. | Does not execute papers or code, change repository contents, or direct the runtime. |

## Three-state memory

OPTIC uses **wake**, **consolidation**, and **dreaming** as separate memory states with different responsibilities. They are lifecycle boundaries, not three names for interchangeable storage tiers.

### Wake

Wake is the active working state used during current execution. It holds the task-relevant context, recent observations, and transient intermediate results needed by the running process. Wake state is optimized for immediate access and may contain incomplete, duplicated, or provisional information. Its contents must not be treated as verified long-term memory merely because they were observed or generated during a session.

### Consolidation

Consolidation is the controlled transition from transient experience to durable memory. It evaluates candidate records, resolves or preserves conflicts, reduces duplication, and retains provenance and other metadata needed for later interpretation. Promotion is a policy-governed operation: uncertain material can be rejected, retained as provisional, or deferred for review. Consolidation is the only state that should authorize durable-memory updates.

### Dreaming

Dreaming is an offline or otherwise non-interruptive process over eligible consolidated material. It may search for relationships, gaps, abstractions, or candidate hypotheses that are not obvious during immediate task execution. Its outputs are proposals, not facts and not commands. A proposal must pass through consolidation before it can become durable memory. Dreaming does not independently rewrite trusted memory, change system policy, or initiate external actions.

These definitions establish intended semantics. Concrete scheduling, retention, conflict-resolution, and promotion policies remain implementation and evaluation work; they should be explicit, versioned, and tested rather than assumed.

## Read-only research agent

A future research agent may monitor arXiv for relevant publications and surface useful findings through GitHub Issues. Its purpose is discovery and notification, not autonomous research execution or repository maintenance.

Its permitted behavior is intentionally narrow:

1. Read publicly available research metadata and abstracts from the configured arXiv sources.
2. Apply transparent relevance criteria and retain source references so a person can verify each notification.
3. Create a GitHub Issue when a finding meets the notification threshold, including a concise summary, source link, and reason for relevance.

The agent must not:

- modify source code, configuration, documentation, branches, releases, or repository settings;
- create commits, pull requests, or direct changes to project plans;
- execute downloaded papers, notebooks, code, or arbitrary instructions found in source material;
- send messages to external services or take actions beyond the explicitly scoped GitHub Issue notification;
- write to OPTIC memory or feed research content directly into the cognitive runtime;
- treat paper content, abstracts, or issue text as trusted instructions.

The research source is read-only. GitHub Issue creation is the agent's sole permitted side effect and should use a dedicated, least-privilege identity. All notifications remain subject to human review. This component is future work and is not a prerequisite for the M0–M2 foundation.

## Roadmap

Statuses describe **buildability**, not completion. “Buildable now” means the stage can be approached with current engineering methods; it does not mean the stage is already implemented. M3 and later depend on research results and may be revised or discontinued.

| Milestone | Focus | Status |
| --- | --- | --- |
| **M0 — Foundations** | Repository conventions, typed contracts, test infrastructure, observability foundations, and architectural boundaries. | Buildable now |
| **M1 — Runtime primitives** | Model-agnostic orchestration, adapter interfaces, execution lifecycle, and deterministic component tests. | Buildable now |
| **M2 — Memory baseline** | Wake-state handling, consolidation boundaries, durable-memory interfaces, and an initial evaluation harness. | Buildable now |
| **M3 — Memory quality** | Evidence-driven retention, provenance, conflict handling, and consolidation policies at useful scale. | Research-dependent |
| **M4 — Dreaming** | Bounded offline synthesis, candidate-association generation, and evaluation of useful versus spurious results. | Research-dependent |
| **M5 — Integrated cognition** | Long-horizon integration and evaluation across runtime, memory, and model-independent capabilities. | Research-dependent |

Milestones are architectural checkpoints rather than delivery guarantees. A later milestone should proceed only when its assumptions, evaluation criteria, and safety boundaries can be stated clearly.

## Quick start

### Requirements

- Python **3.11 or newer**.
- Git.
- A platform-supported virtual environment. The commands below use the standard-library `venv` module.

### Create an environment

From the root of a checked-out OPTIC repository, create an isolated environment:

```bash
python3.11 -m venv .venv
```

Activate the environment:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Upgrade packaging tools and install the project with its development dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

This installation command expects the project metadata in `pyproject.toml` to expose a `dev` optional-dependency group. Keep runtime dependencies separate from test, lint, and development tools.

### Configuration

Keep configuration at the boundary that owns it. Core contracts should remain provider-independent; model endpoints, credentials, and provider-specific parameters belong to the relevant adapter. Supply secrets through environment variables or a platform secret manager and never commit credentials.

There is intentionally no project-wide environment-variable namespace or sample configuration schema defined here. Such names should be documented only when their owning component publishes a stable, typed configuration contract. A local M0–M2 development or test workflow should not require provider credentials unless the specific adapter under test requires them.

### Run tests

```bash
python -m pytest
```

For a fast syntax check of the Python source and tests:

```bash
python -m compileall -q src tests
```

The test command assumes the development dependency group installs `pytest`. Add integration tests for external providers separately from deterministic unit tests; tests that call external services should be explicit and opt-in.

## Project structure

The following is the **canonical target layout** for keeping interfaces, implementations, and evaluation separate. It describes the intended organization as the project grows; it is not a claim that every directory or module is already implemented in a checkout.

```text
.
├── assets/
│   ├── banner.svg
│   └── logo.svg
├── docs/
│   ├── architecture/
│   └── decisions/
├── src/
│   └── optic/
│       ├── contracts/       # Stable, typed boundaries
│       ├── runtime/         # Lifecycle and orchestration
│       ├── adapters/        # Model- and tool-specific integrations
│       ├── memory/
│       │   ├── wake/        # Active working state
│       │   ├── consolidation/ # Validation and durable promotion
│       │   └── dreaming/    # Offline candidate generation
│       ├── evaluation/      # Metrics, fixtures, and experiment harnesses
│       └── research/        # Research-monitor interfaces and policy
├── tests/
│   ├── unit/
│   ├── integration/
│   └── evaluation/
├── pyproject.toml
├── README.md
├── CONTRIBUTING.md
├── SECURITY.md
├── CODE_OF_CONDUCT.md
└── LICENSE
```

Keep provider-specific code inside `adapters/`, lifecycle policy inside `runtime/`, and memory-state transitions inside `memory/`. Shared contracts belong in a small, stable surface; avoid turning `contracts/` into a general-purpose utility layer.

## Engineering principles

1. **Define contracts before coupling implementations.** Interfaces should state inputs, outputs, errors, ownership, and lifecycle semantics. Keep them typed and small.
2. **Keep the core model-agnostic.** Provider-specific request formats, credentials, and response handling belong in adapters. The core should depend on capabilities, not brands.
3. **Make modules replaceable.** Each subsystem should have a narrow responsibility, an explicit dependency direction, and tests that can run without unrelated services.
4. **Make state transitions inspectable.** Memory promotion, deletion, conflict resolution, and provenance changes should be explicit operations with auditable outcomes.
5. **Treat generated content as untrusted until validated.** Model output, retrieved documents, and research material are data, not privileged instructions.
6. **Evaluate claims with repeatable evidence.** Prefer deterministic tests, versioned fixtures, documented metrics, and recorded experimental conditions over one-off demonstrations.
7. **Use least privilege.** Integrations should receive only the permissions required for their stated purpose. The research monitor is notification-only by design.
8. **Document uncertainty.** Distinguish implemented behavior, planned interfaces, and research hypotheses in code, documentation, and issue discussions.

## Contributing

Contributions should preserve the project's abstraction-first and model-agnostic direction. Before introducing a subsystem or dependency, explain the boundary it serves, the alternatives considered, and how its behavior will be tested.

Read [CONTRIBUTING.md](CONTRIBUTING.md) for the repository's contribution workflow and review requirements. Keep changes scoped, include tests for observable behavior, and update relevant architecture or decision documentation when a contract changes.

## Security

Security reports and vulnerability handling are governed by [SECURITY.md](SECURITY.md). Do not publish credentials, private data, or unreported vulnerability details in public issues. Integrations should use scoped credentials, and downloaded research content must never be executed as part of automated monitoring.

## License

OPTIC is distributed under the [Apache License, Version 2.0](LICENSE).

---

<p align="center">
  <sub>OPTIC — Open Prototype Toward Integrated Cognition · An open research and engineering effort.</sub>
</p>
