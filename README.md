# OPTIC

<p align="center">
  <img src="assets/banner.svg" alt="OPTIC — Open cognitive architecture" width="100%">
</p>

<p align="center">
  <img src="assets/logo.svg" alt="OPTIC logo" width="112">
</p>

<h3 align="center">An abstraction-first path toward artificial general intelligence.</h3>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache--2.0-blue.svg" alt="Apache 2.0"></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB.svg" alt="Python">
  <img src="https://img.shields.io/badge/CodeQL-enabled-2ea44f.svg" alt="CodeQL">
  <img src="https://img.shields.io/badge/Dependabot-enabled-025E8C.svg" alt="Dependabot">
  <img src="https://img.shields.io/badge/Discussions-open-8957e5.svg" alt="Discussions">
</p>

---

## What is OPTIC?

OPTIC is an open-source research and engineering project pursuing a long-term path toward artificial general intelligence (AGI).

Its central design principle is simple:

**Build general cognitive capabilities through composable abstractions rather than coupling the system to a single model, provider, or implementation.**

OPTIC is designed around:

- **Abstraction-first engineering:** stable interfaces separate capabilities from implementations.
- **Model agnosticism:** reasoning backends can be replaced without redesigning the entire system.
- **Modularity:** cognitive subsystems evolve independently behind explicit contracts.
- **Persistent memory:** a three-state architecture supports active cognition, consolidation, and background dreaming.
- **Observable behavior:** evaluation and explicit interfaces make system behavior inspectable.
- **Incremental research:** practical milestones provide a foundation for more ambitious research.

OPTIC is not presented as an existing AGI system. It is an evolving architecture and research program intended to investigate the engineering foundations of increasingly general intelligence.

## Architecture

The architecture separates interfaces, reasoning, memory, tools, orchestration, research, and evaluation.

```mermaid
flowchart TB
    U[Human / External Interfaces]

    subgraph CORE["OPTIC Cognitive Architecture"]
        O[Orchestrator]

        subgraph COG["Cognitive Subsystems"]
            I[Interfaces]
            R[Reasoning Engine]
            M[Memory Architecture]

            subgraph STATES["Three-State Memory"]
                W[Wake]
                C[Consolidation]
                D[Dreaming]
            end

            T[Tool Abstraction Layer]
        end

        E[Evaluator]
    end

    A[Model Adapters]
    X[External Tools and Services]
    RA[Read-Only Research Agent]
    ARXIV[arXiv]

    U <--> I
    I <--> O
    O <--> R
    O <--> M
    O <--> T

    M <--> W
    M <--> C
    M <--> D

    R <--> A
    T <--> X

    O --> E
    E --> O

    ARXIV --> RA
    RA -->|Issue notifications only| U

    classDef core fill:#182943,stroke:#54d9e8,color:#eaf8ff
    classDef memory fill:#242344,stroke:#9b8bff,color:#f2efff
    classDef research fill:#352b21,stroke:#f2b866,color:#fff2dc

    class O,I,R,T,E core
    class M,W,C,D memory
    class RA,ARXIV research
```

### Architectural responsibilities

| Component | Responsibility |
|---|---|
| Interfaces | Human and programmatic interaction |
| Reasoning | Model-independent reasoning abstractions |
| Memory | Persistent cognitive state |
| Wake | Active, immediately accessible cognition |
| Consolidation | Organization and integration of accumulated memories |
| Dreaming | Background exploration and associative processing |
| Tools | Explicit contracts for external capabilities |
| Orchestrator | Coordinates cognitive subsystems and execution |
| Research agent | Monitors arXiv and reports relevant research |
| Evaluator | Measures behavior, reliability, and capability |

### Three-state memory

OPTIC uses three complementary memory states:

1. **Wake:** information and context available to the active reasoning process.
2. **Consolidation:** processes that organize, integrate, and maintain accumulated information.
3. **Dreaming:** background processing for exploration, association, and hypothesis generation.

These states are architectural abstractions. Their implementation can evolve independently as research and evaluation improve.

### Research agent

The research agent is deliberately read-only.

Its responsibilities are limited to:

- Monitoring relevant arXiv publications.
- Identifying potentially relevant research.
- Producing concise summaries and metadata.
- Notifying maintainers through GitHub Issues.

It does not automatically modify source code, merge changes, execute arbitrary research code, or make repository changes.

## Development roadmap

OPTIC progresses through six milestones.

| Milestone | Focus | Status |
|---|---|---|
| M0 | Foundations and engineering contracts | Buildable now |
| M1 | Model-agnostic reasoning interfaces | Buildable now |
| M2 | Memory and orchestration foundations | Buildable now |
| M3 | Advanced cognitive integration | Research-dependent |
| M4 | Adaptive and persistent cognition | Research-dependent |
| M5 | Generality and AGI-oriented evaluation | Research-dependent |

See [ROADMAP.md](ROADMAP.md) for deliverables and acceptance criteria.

## Quick start

### Requirements

- Python 3.11 or newer
- Git
- A supported operating system
- Optional model-provider credentials for integrations that require them

### Clone the repository

```bash
git clone <repository-url>
cd OPTIC
```

### Create an isolated environment

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
```

### Install the project

```bash
python -m pip install --upgrade pip
python -m pip install -e .
```

The editable installation assumes the repository's Python packaging metadata is configured. Optional development dependencies should be installed according to the project's packaging configuration.

### Configuration

Start from the provided environment template:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Configure only the credentials required by the integrations you intend to use.

Never commit real secrets or private credentials.

### Development checks

Where configured, run the project test suite:

```bash
python -m pytest
```

Run available static analysis and security checks according to the repository's development configuration.

## Project structure

The following is the intended architectural organization. Individual directories and implementation details can evolve as milestones are completed.

```text
OPTIC/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   ├── PULL_REQUEST_TEMPLATE/
│   └── dependabot.yml
├── assets/
│   ├── logo.svg
│   └── banner.svg
├── optic/
│   ├── interfaces/
│   ├── reasoning/
│   ├── memory/
│   │   ├── wake/
│   │   ├── consolidation/
│   │   └── dreaming/
│   ├── tools/
│   ├── orchestration/
│   ├── research/
│   └── evaluation/
├── tests/
├── .editorconfig
├── .env.example
├── .gitignore
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── LICENSE
├── README.md
├── ROADMAP.md
└── SECURITY.md
```

## Engineering principles

### Model independence

Model providers are implementation details behind explicit abstractions.

### Explicit contracts

Subsystems should communicate through documented interfaces with defined inputs, outputs, and failure behavior.

### Incremental development

Each milestone should provide independently testable engineering value.

### Reproducibility

Evaluation should be measurable, repeatable, and documented.

### Security and responsibility

Security, privacy, transparency, and responsible research are foundational engineering requirements.

## Contributing

Contributions are welcome.

Before submitting changes, review:

- [Contributing guidelines](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)

Please use GitHub Issues for bugs, proposals, and technical discussion.

For community discussion, use the repository's GitHub Discussions section.

## Security

Please consult [SECURITY.md](SECURITY.md) for responsible vulnerability reporting.

Do not disclose credentials, API keys, or private research data in public issues.

## License

OPTIC is distributed under the Apache License 2.0.

See [LICENSE](LICENSE) for the complete license text.

---

<p align="center">
  <strong>OPTIC</strong><br>
  Building the foundations for increasingly general cognition.
</p>
