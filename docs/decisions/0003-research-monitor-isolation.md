# ADR 0003: Keep Research Monitor outside cognitive runtime

- Status: Accepted
- Date: 2026-12-22

## Context

External papers, abstracts, and generated summaries are untrusted. The project needs an independent way to discover relevant work without letting arbitrary source text or an automation credential modify core code or memory.

## Decision

Research Monitor is a separate package. It retrieves public metadata, applies transparent triage, creates local reports, and may optionally create GitHub Issues. It cannot read cognitive memory or write repository files, branches, commits, or pull requests.

## Consequences

- Research discovery can be run without a model API key.
- GitHub notifications are optional and limited to Issues.
- A human evaluates findings before changing architecture.
- Keyword scores are not scientific assessments.
