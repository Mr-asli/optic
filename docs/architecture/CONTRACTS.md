# Public Contracts

## Model adapter

`optic_core.adapters.base.ModelAdapter` defines a synchronous method:

```python
complete(request: ModelRequest) -> ModelResponse
```

Implementations must keep vendor SDK types out of public contracts, enforce their own timeout and response bounds, avoid logging secrets or full prompts, normalize failures, document retry safety, and return model/provider identity. OPTIC does not automatically retry model generation requests.

Bundled adapters:

- `MockModelAdapter`: deterministic test infrastructure, not a reasoning model.
- `OpenAICompatibleAdapter`: bounded Chat Completions-compatible adapter; endpoint compatibility must be verified by the deployment.
- `OllamaAdapter`: native non-streaming `POST /api/chat`, `/api/tags` model listing, bounded request/response sizes, endpoint policy, timeout, health check and normalized metadata/errors.

See the [Ollama provider guide](../providers/OLLAMA.md).

## Task lifecycle

`TaskRequest` requires a stable task ID and non-empty prompt. `TaskResult` reports `pending`, `running`, `succeeded`, or `failed`; the current orchestrator returns synchronously. Intermediate states are contract vocabulary, not a claim of asynchronous scheduling.

## Immutable metadata

Task, model, response and memory contract metadata accept only bounded JSON-compatible values. Nested mappings become read-only mappings; nested arrays become tuples; non-finite numbers, unsupported objects and excessive nesting/size are rejected. Serialization boundaries must explicitly convert immutable values back to JSON-compatible dictionaries/lists.

## Memory record

A `MemoryRecord` has ID, content, source, timestamp, tags and metadata. Its content digest normalizes case and whitespace; this is a deterministic duplicate heuristic, not semantic equivalence. SQLite is the runtime default; JSON remains available as an explicit compatibility backend and is imported non-destructively once by content checksum when present.

## Scientific knowledge records

`optic_core.knowledge` exposes `Source`, `Document`, `Claim`, `Evidence`, `ResearchQuestion`, `Hypothesis`, `Experiment`, `ExperimentResult`, `ScientificModel` and `Relationship`. All have stable IDs, timestamps, version numbers and frozen metadata. Links are checked by SQLite foreign keys and explicit pre-insert validation.

Epistemic status changes use explicit review methods (`transition_claim`, `transition_hypothesis`, `transition_scientific_model`, `transition_relationship`) with reviewer, rationale and evidence requirements. Directly constructing a record with a promoted status does not authorize storage. Updates require `expected_version` to avoid stale writes.

## Discovery contracts

The eight-stage `DiscoveryPipeline` accepts typed knowledge records and returns `DiscoveryReport` and `StageReport` structures. Incomplete stages are marked `completed_with_gaps`; the report does not imply scientific validation. Experiments are designs until ExperimentResult records exist.

## Research source records

`optic_research_common.ResearchRecord` is the normalized metadata contract for Crossref, OpenAlex and Semantic Scholar adapters. It is intentionally limited to bibliographic fields and source provenance. The two consuming workflows map it into their own `ResearchItem` types and retain separate policy/persistence.

## Research item

Research Monitor `ResearchItem` and Agent `ResearchItem` preserve canonical source ID, title, abstract/summary, authors, dates, URL and source. Relevance values are explainable triage only. External content is untrusted data and never executable instructions.

## Compatibility policy

Public contract changes should be additive where possible. Breaking changes require an ADR, a migration or compatibility layer for persisted data, tests of old/new representations and documentation of the support window.
