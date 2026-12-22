# Public Contracts

## Model adapter

`optic_core.adapters.base.ModelAdapter` defines one synchronous method:

```python
complete(request: ModelRequest) -> ModelResponse
```

Implementations must:

- Keep vendor SDK types out of public OPTIC contracts.
- Enforce their own network timeout and response-size limits.
- Never log credentials or full sensitive prompts by default.
- Normalize provider errors at the adapter boundary.
- Document whether a request can be safely repeated. OPTIC does not retry automatically.
- Return a `ModelResponse` with provider and model identity.

The bundled `MockModelAdapter` is deterministic test infrastructure, not a useful reasoning model.

## Task lifecycle

`TaskRequest` requires a stable task ID and non-empty prompt. `TaskResult` reports `pending`, `running`, `succeeded`, or `failed`; the current orchestrator returns a terminal result synchronously. The intermediate statuses are part of the contract for future lifecycle expansion, not a claim that asynchronous scheduling exists.

## Memory record

A `MemoryRecord` has an ID, content, source, creation timestamp, tags, and metadata. Its content digest normalizes case and whitespace before hashing. This digest is a deterministic duplicate heuristic, not semantic equivalence.

## Dream proposal

A `DreamProposal` must reference at least two source records and has status `candidate`. The contract rejects any other status in this baseline. A candidate is not a fact, recommendation, or executable instruction.

## Research item

Research records preserve source ID, title, abstract/summary, authors, publication/update dates, canonical URL, categories, source, relevance score, and matched phrases. The URL must be HTTP(S). Relevance is explainable phrase matching only.

## Compatibility policy

Public contract changes should be additive where possible. Breaking changes require:

1. An ADR describing the reason and alternatives.
2. A migration or compatibility layer for persisted data.
3. Tests for old and new representations.
4. Documentation of the supported compatibility window.
