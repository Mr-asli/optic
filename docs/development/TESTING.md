# Testing and Quality Gates

## Local setup

```bash
python -m pip install -e ".[dev]"
```

## Required checks

```bash
python -m pytest
ruff check src tests
ruff format src tests  # optional formatter
mypy src/optic_core
optic-research validate examples/research.json
```

## Test strategy

- **Unit tests:** contract validation, configuration bounds, scoring, parsing, and serialization.
- **Boundary tests:** malformed XML, unsafe URLs, duplicate IDs, invalid repository names, missing credentials, and adapter failures.
- **Persistence tests:** round-trip, duplicate handling, corrupted files, and atomic replacement behavior.
- **Integration tests:** task-to-adapter execution, memory consolidation, snapshot-to-dashboard generation, and GitHub publisher behavior with a mocked transport.
- **Regression tests:** every fixed defect should gain a test that fails before the fix.

Network calls are not made by the default test suite. GitHub and arXiv integrations must be tested with deterministic fixtures or mocked transports.

## Before a change is accepted

1. State the intended behavior and affected contracts.
2. Enumerate failure modes, invalid inputs, and resource limits.
3. Decide compatibility and migration implications.
4. Add tests for normal, boundary, and failure paths.
5. Implement the smallest coherent change.
6. Run all checks and inspect the final diff.
7. Update documentation and the roadmap status honestly.

## Performance and reliability

Avoid unbounded queues, unbounded response reads, implicit retries, and unbounded loops. Add benchmarks only when there is a measurable performance question; do not optimize based on intuition alone.
