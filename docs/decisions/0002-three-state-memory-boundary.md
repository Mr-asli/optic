# ADR 0002: Preserve Wake, Consolidation, and Dreaming boundaries

- Status: Accepted
- Date: 2026-12-22

## Context

The project vision distinguishes active context, controlled durable integration, and offline candidate exploration. Collapsing these responsibilities would allow unverified content to become durable state implicitly.

## Decision

Implement three separate components. Wake is bounded and transient. Consolidation is the only included component that writes durable memory. Exact normalized-content duplicates retain secondary source IDs and provenance metadata rather than silently losing the additional source. Dreaming emits candidate proposals only and has no persistence dependency.

## Consequences

- State transitions are explicit and testable.
- Candidate hypotheses cannot be automatically promoted by the dreaming component.
- The initial association mechanism is intentionally simple and does not claim learned cognition.
- Future semantic consolidation requires provenance, conflict policy, evaluation, and migration design.
