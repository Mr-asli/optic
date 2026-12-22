# ADR 0001: Abstraction-first subsystem boundaries

- Status: Accepted
- Date: 2026-12-22

## Context

OPTIC is intended to remain extensible across model providers and implementation technologies. Coupling the core to a vendor SDK would make architecture changes expensive and constrain future experiments.

## Decision

Define provider-neutral contracts and a `ModelAdapter` protocol. Runtime orchestration depends on the protocol. Vendor-specific implementations remain replaceable adapters. The initial release includes only a deterministic mock adapter.

## Consequences

- Core tests run without network access or credentials.
- A real provider can be added without changing task contracts.
- Adapter authors must handle timeout, authentication, error normalization, and provider-specific constraints.
- The abstraction does not improve model reasoning quality by itself.
