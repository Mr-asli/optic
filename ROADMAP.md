# OPTIC Development Roadmap

## Vision

OPTIC is a long-term open-source engineering and research effort toward artificial general intelligence.

The roadmap is organized into six milestones, M0 through M5.

The early milestones focus on practical, testable infrastructure. Later milestones introduce research-dependent capabilities whose feasibility and implementation must be established through experimentation.

The roadmap is not a claim that AGI is currently achievable through the proposed architecture.

## Development philosophy

The roadmap follows five principles:

1. **Abstraction before coupling:** define stable interfaces before committing to implementations.
2. **Model agnosticism:** avoid architecture-wide dependencies on individual model providers.
3. **Composable capabilities:** isolate reasoning, memory, tools, and orchestration.
4. **Evidence-driven advancement:** use measurable acceptance criteria rather than feature counts.
5. **Research-aware planning:** explicitly distinguish engineering deliverables from unresolved scientific questions.

## Status definitions

| Status | Meaning |
|---|---|
| Buildable now | Can be implemented using established software engineering methods |
| In progress | Implementation has started but acceptance criteria remain incomplete |
| Research-dependent | Requires experimentation or unresolved research advances |
| Complete | Acceptance criteria have been met and verified |

The status labels describe intended implementation feasibility, not a claim that every deliverable is already implemented.

---

# M0 — Foundations and engineering contracts

**Status:** Buildable now

**Research dependency:** None for core engineering deliverables.

### Objective

Establish the repository, Python development environment, architecture boundaries, and quality standards required for subsequent work.

### Capabilities

- Reproducible Python development environment.
- Consistent configuration and logging.
- Structured error handling.
- Basic interface and configuration abstractions.
- Automated testing infrastructure.
- Documented architecture and contribution procedures.

### Deliverables

1. Repository conventions and package organization.
2. Python packaging configuration.
3. Configuration loading and validation.
4. Structured logging.
5. Common error and result types.
6. Test framework and CI integration.
7. Initial architecture documentation.
8. Security and dependency management practices.

### Acceptance criteria

- The project installs in a clean Python environment.
- Configuration validation detects missing or invalid settings.
- Secrets are not required to run basic tests.
- Core abstractions have automated unit tests.
- CI can run the baseline test suite.
- Dependencies are explicitly declared.
- Public interfaces are documented.
- Development setup is reproducible.

### AGI-research dependency

None for this milestone. M0 is conventional software engineering.

---

# M1 — Model-agnostic reasoning interfaces

**Status:** Buildable now

**Research dependency:** None for the interface layer; reasoning quality depends on selected models.

### Objective

Create a model-independent reasoning architecture that allows multiple reasoning implementations to operate through stable contracts.

### Capabilities

- Provider-independent model interfaces.
- Pluggable reasoning backends.
- Structured requests and responses.
- Context and token-budget abstractions.
- Timeout and retry policies.
- Explicit capability declarations.

### Deliverables

1. Base model adapter protocol.
2. Request and response schemas.
3. Provider adapter abstraction.
4. Reasoning engine interface.
5. Model capability registry.
6. Error normalization.
7. Mock model implementation.
8. Integration tests.

### Acceptance criteria

- A mock model can be used without external credentials.
- Model adapters follow the same public interface.
- Provider-specific details remain isolated.
- Failures are normalized into documented error types.
- Reasoning components can be tested independently.
- Adding another provider does not require redesigning the orchestrator.

### AGI-research dependency

No fundamental AGI research is needed to build the interfaces.

Improving general reasoning capabilities remains an empirical model and research problem.

---

# M2 — Memory and orchestration foundations

**Status:** Buildable now

**Research dependency:** None for baseline persistence and orchestration; advanced memory behavior is an open research area.

### Objective

Implement the initial three-state memory architecture and the orchestration mechanisms that coordinate cognitive components.

### Three-state memory architecture

#### Wake

The active memory state.

Responsibilities:

- Maintain immediately relevant context.
- Provide working information to reasoning.
- Track active tasks and session state.
- Support retrieval of relevant information.

#### Consolidation

The integration and organization state.

Responsibilities:

- Organize accumulated information.
- Identify duplicates and inconsistencies.
- Maintain metadata and provenance.
- Prepare information for long-term storage.
- Apply explicit retention policies.

#### Dreaming

The background exploration state.

Responsibilities:

- Explore associations between stored information.
- Generate candidate hypotheses.
- Identify potentially useful connections.
- Produce proposals for subsequent evaluation.

Dreaming outputs must not automatically become verified facts.

### Deliverables

1. Memory state interfaces.
2. Wake memory implementation.
3. Consolidation pipeline.
4. Dreaming process interface.
5. Persistent storage abstraction.
6. Memory retrieval interface.
7. Orchestration engine.
8. Task lifecycle model.
9. Memory provenance and metadata.
10. Integration and lifecycle tests.

### Acceptance criteria

- Each memory state has a documented interface.
- Wake supports bounded working context.
- Consolidation can process and organize stored records.
- Dreaming can generate candidate outputs without asserting their validity.
- Memory operations preserve provenance.
- Storage can be replaced behind an abstraction.
- Orchestration coordinates reasoning and memory.
- State transitions are observable and testable.
- Failures do not silently corrupt persistent memory.

### AGI-research dependency

Basic memory and orchestration are conventional engineering.

The effectiveness of consolidation, associative processing, and dreaming as contributors to general intelligence requires further research and evaluation.

---

# M3 — Advanced cognitive integration

**Status:** Research-dependent

**Research dependency:** Significant.

### Objective

Investigate whether the independent cognitive subsystems can be integrated into more coherent, context-sensitive cognitive processes.

### Capabilities under investigation

- Cross-session context continuity.
- Improved memory retrieval.
- Multi-step reasoning coordination.
- Hypothesis evaluation.
- Iterative planning.
- Adaptive information prioritization.
- Context-sensitive tool selection.

### Deliverables

1. Integrated cognitive execution pipeline.
2. Memory-reasoning coordination experiments.
3. Multi-step task planning prototypes.
4. Hypothesis evaluation framework.
5. Context continuity experiments.
6. Comparative evaluation reports.
7. Failure analysis and architectural revisions.

### Acceptance criteria

- Integration behavior is measurable.
- Multi-step execution has explicit state and failure handling.
- Memory retrieval can be evaluated against defined baselines.
- Hypotheses are distinguishable from verified information.
- Experiments are reproducible.
- Performance improvements are demonstrated against baselines.
- Architectural claims are supported by experimental results.

### AGI-research dependency

This milestone requires investigating unresolved questions about memory integration, reasoning coordination, and generalization.

Its scope must be adjusted according to experimental evidence.

---

# M4 — Adaptive and persistent cognition

**Status:** Research-dependent

**Research dependency:** Significant.

### Objective

Investigate persistent cognitive adaptation while maintaining explicit control, evaluation, and reliability boundaries.

### Capabilities under investigation

- Long-term information integration.
- Adaptive reasoning strategies.
- Improved task transfer.
- Self-evaluation.
- Resource-aware cognitive scheduling.
- Controlled learning from feedback.
- Longitudinal capability measurement.

### Deliverables

1. Persistent cognitive state experiments.
2. Adaptive strategy selection prototype.
3. Feedback integration interfaces.
4. Longitudinal evaluation framework.
5. Resource scheduling mechanisms.
6. Reliability and regression monitoring.
7. Safety and oversight documentation.

### Acceptance criteria

- Adaptation is observable and measurable.
- Changes to persistent state are traceable.
- Feedback cannot silently override established safety constraints.
- Evaluation includes regression tests.
- Performance is assessed across multiple tasks.
- Resource usage is measured.
- Unintended behavioral changes can be detected and investigated.

### AGI-research dependency

Persistent adaptation and transferable cognitive improvement remain difficult research questions.

Implementation must be driven by validated experiments rather than assumptions about emergent intelligence.

---

# M5 — Generality and AGI-oriented evaluation

**Status:** Research-dependent

**Research dependency:** Fundamental.

### Objective

Develop rigorous evaluation and research infrastructure for assessing increasingly general cognitive capabilities.

This milestone does not presume that AGI will be achieved.

### Capabilities under investigation

- Cross-domain generalization.
- Transfer between unfamiliar tasks.
- Long-horizon problem solving.
- Robustness under changing conditions.
- Knowledge integration.
- Autonomous task decomposition within explicit constraints.
- Consistency and reliability across contexts.

### Deliverables

1. General capability evaluation suite.
2. Cross-domain task benchmarks.
3. Transfer-learning experiments.
4. Long-horizon evaluation protocols.
5. Reproducibility infrastructure.
6. Comparative architecture reports.
7. External research collaboration framework.
8. Documented limitations and failure cases.

### Acceptance criteria

- Evaluation tasks cover multiple domains.
- Benchmark methodology is documented.
- Results are reproducible.
- Generalization is distinguished from memorization.
- Failure cases are reported.
- Comparisons use consistent evaluation conditions.
- Claims about general intelligence are supported by substantial evidence.
- Limitations remain publicly documented.

### AGI-research dependency

This milestone depends on major advances in understanding and engineering general intelligence.

It must remain exploratory until the required scientific and technical evidence exists.

---

## Cross-cutting infrastructure

The following concerns apply across all milestones.

### 1. Security

- Protect credentials and private data.
- Use explicit permission boundaries.
- Validate untrusted inputs.
- Audit external integrations.
- Keep dependencies maintained.

### 2. Observability

- Structured logging.
- Traceable execution.
- Explicit subsystem state.
- Failure classification.
- Resource measurement.

### 3. Evaluation

- Automated unit and integration tests.
- Regression tests.
- Reproducible experiments.
- Documented baselines.
- Explicit acceptance criteria.

### 4. Modularity

- Stable interfaces.
- Replaceable implementations.
- Limited cross-subsystem coupling.
- Versioned contracts where necessary.

### 5. Research agent

The read-only research agent monitors arXiv for relevant publications.

Its responsibilities are limited to research discovery and notification.

- No automatic source-code modification.
- No autonomous merging.
- No unrestricted external execution.
- Relevant findings are reported through GitHub Issues.
- Maintainers review and validate research before adoption.

---

## Milestone summary

| Milestone | Primary focus | Feasibility |
|---|---|---|
| M0 | Foundations | Buildable now |
| M1 | Reasoning abstractions | Buildable now |
| M2 | Memory and orchestration | Buildable now |
| M3 | Cognitive integration | Research-dependent |
| M4 | Persistent adaptation | Research-dependent |
| M5 | Generality evaluation | Research-dependent |

## Progress policy

A milestone should not be marked complete solely because its code exists.

Completion requires:

1. Working implementation.
2. Documented interfaces.
3. Automated tests.
4. Verified acceptance criteria.
5. Documented limitations.
6. Reproducible evidence where applicable.

The roadmap is intentionally evolutionary. New research, engineering constraints, and experimental results may justify changes.

---

**OPTIC — An open, modular path toward increasingly general cognition.**
