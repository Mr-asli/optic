# Open Frontier and OPTIC Core Boundaries

## Ownership

| Information | Authoritative owner | Notes |
|---|---|---|
| Runtime contracts, memory behavior, adapters, scientific records, experiments, results, models and Core capabilities | `optic_core` | The Core is the authoritative implementation and scientific knowledge store. |
| Research proposal, discussion, contributor review, challenge history, reviewer decisions, attribution and integration decisions | GitHub-native Open Frontier process | Issues, Discussions, pull requests and versioned documents provide the process history. |
| Read-only bibliography transport and normalized external source records | `optic_research_common` | Shared transport does not merge Research Agent and Research Monitor lifecycles. |
| Candidate retrieval and preliminary relevance assessment | Research Agent | Candidate output is not validated scientific knowledge. |
| Source polling, snapshot/change detection and optional notification | Research Monitor | Operational monitoring state is not the scientific knowledge store. |

## No duplicate scientific authority

Open Frontier must not create a second canonical copy of Source, Document, Claim, Evidence, Hypothesis, Experiment, ExperimentResult, ScientificModel, or Relationship records. It may attach proposal-specific context and review history to a GitHub item, but it does not claim that context is an authoritative scientific record.

When a contribution is accepted into Core, the Core record is created or updated through its supported knowledge-store API. The Frontier issue or discussion then links to the stable Core `record_id` and, where useful, the committed record version. The GitHub discussion remains the history of the participation and decision process; Core remains the authority for the scientific record.

## Transfer boundary

A transfer is not a file copy between two databases. It is a reviewed change with:

1. The source Frontier issue/discussion and contributor attribution.
2. The exact claim, evidence, experiment, result, model, or capability being transferred.
3. Provenance for source versions, methods, data, and limitations.
4. A Core PR that uses current Core contracts and tests.
5. The Core record ID/version after merge, linked back from the Frontier item.

Do not invent a Core ID before the Core record is committed. If the contribution is retained only as an experimental result, label it accordingly and do not imply Core integration.

## Dependency direction

Core must remain useful if Open Frontier is disabled or discontinued. Core must not import or require GitHub issue state, discussions, labels, or a Frontier database at runtime. Frontier uses published behavior and reviewed pull requests; it does not reach into private Core internals as an integration contract.

A separate public cross-repository protocol is deferred until a real external consumer or second repository requires it. The current repository-native process does not justify publishing every internal Core model as a public schema.

## No Frontier Lab in this release

Do not add another repository, database service, experiment runner, or isolated lab platform merely in anticipation of future scale. Introduce such infrastructure only after a concrete workload, security boundary, storage requirement, and maintenance owner have been demonstrated.
