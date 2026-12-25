# Contributing to OPTIC

Thank you for helping improve OPTIC (Open Prototype Toward Integrated Cognition). Contributions should preserve its abstraction-first, model-agnostic, modular direction and keep implemented engineering baselines separate from research-dependent hypotheses.

## Before implementation

1. Read `README.md`, `ROADMAP.md`, and the relevant architecture decision records.
2. Search existing Issues and pull requests for related work.
3. For architecture, memory, persistence, security, or public-contract changes, open an Issue first and document the rationale.
4. Identify the owner of each affected interface and every downstream consumer.
5. Do not include secrets, private data, or material you are not permitted to contribute.

## Senior-engineering implementation standard

Before writing code, describe:

- The behavior and responsibility being added or changed.
- Expected inputs, outputs, invariants, and invalid states.
- Failure modes: network loss, timeout, malformed data, partial writes, duplicate events, resource exhaustion, and adapter errors as applicable.
- Compatibility impact on public contracts, configuration, stored data, and supported Python versions.
- Security and trust boundaries, including whether input is external or model-generated.
- Tests that should fail before the fix and pass after it.

Then implement the smallest cohesive change. Avoid speculative abstractions with no current consumer, hidden global state, unbounded work, silent data loss, and automatic retries without idempotency guarantees.

## Development setup

Python 3.11+ is required.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Run checks before submitting:

```bash
python -m pytest
ruff check src tests
ruff format src tests  # optional formatter
mypy src/optic_core
optic-research validate examples/research.json
```

If a check cannot be run, state why and what remains unverified. Network integrations must be tested with fixtures or mocked transports; the default test suite must not require credentials or internet access.

## Architecture rules

- Keep model-provider SDKs behind `ModelAdapter` implementations.
- Keep research sources behind the `ResearchSource` contract.
- Preserve Wake, Consolidation, and Dreaming responsibilities.
- Dream proposals are candidates, never facts or executable instructions.
- Durable writes must have explicit failure behavior and preserve provenance.
- External research text and model output are untrusted input.
- Research Monitor may create Issues only; it must not modify code, settings, branches, commits, or pull requests.
- Do not mark a roadmap milestone complete without tests and acceptance evidence.

## Compatibility and persistence

Changes to persisted schemas require a version increment or a documented compatible extension, migration tests, backup guidance, and rollback notes. Never silently reinterpret or discard existing user data.

## Pull request process

1. Create a focused branch from the latest `main`.
2. Make logically grouped commits.
3. Describe the design, compatibility impact, risks, and tests in the PR template.
4. Link relevant Issues and update docs/roadmap as needed.
5. Address review feedback and keep the branch current.
6. Ensure required CI checks pass and obtain maintainer approval.

Use clear commit messages. Do not force-push in a way that discards collaborators' work.

## License and conduct

By submitting a contribution, you confirm that you have the right to submit it under Apache License 2.0. Follow `CODE_OF_CONDUCT.md`. Do not submit third-party material unless its license is compatible and its origin is documented.

## 0.6.0 subsystem boundaries

- Put provider-independent runtime contracts and deterministic core behavior in `optic_core`.
- Put normalized read-only scholarly transport in `optic_research_common`; keep provider secrets out of records and snapshots.
- Keep Research Agent and Research Monitor lifecycle, policy, stores, CLIs and side effects separate. Do not import one package from the other.
- Keep Source/Document/Claim/Evidence/Hypothesis/Experiment/Result provenance in `optic_core.knowledge`, not episodic memory.
- Add discovery stages only with observable inputs/outputs, explicit gaps, and tests for negative, mixed and failure outcomes.
- Scientific calculations must state units, assumptions, domain limits and reference-value tests.
- Cognition heuristics must be labeled as heuristics; do not imply calibrated probabilities or AGI.
- Improvement promotion requires reproducible evaluation evidence, security/compatibility/test gates, a human reviewer and rollback reference. Never execute source code obtained from research or untrusted model output.


## Open Frontier contribution process

Choose the matching Research, Engineering, Domain Expert or Documentation Issue form. Start with a low-friction description of the problem and motivation; provide formal methods, baselines, failure analysis and reproducibility details as the proposal moves toward experimentation. Research validity and Core integration suitability are separate review decisions. Negative and inconclusive results are welcome when methods and limitations are clear.

Triage within 72 hours and pull-request review within 7 days are operational targets, not guarantees. A new Challenge should be opened only when at least two reviewers are available; pause new Challenges when review capacity is insufficient. Stars, reactions, contribution counts and activity do not substitute for evidence or review. See `docs/frontier/CHARTER.md`, `BOUNDARIES.md`, `LIFECYCLE.md` and `GATEWAYS.md`.
