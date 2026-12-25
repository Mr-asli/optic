# Open Frontier Lifecycle and Decisions

Open Frontier tracks research maturity separately from Core integration suitability.

## Research lifecycle

| State | Meaning | Required record |
|---|---|---|
| Proposed | A question, problem, or idea has been submitted. | Problem/question, idea, motivation. |
| Accepted for Investigation | Reviewers consider it worth investigating; no truth claim is implied. | Scope, owner/reviewers, next validation step. |
| Experimental | A method, analysis, replication, or experiment is underway or has produced preliminary output. | Method, data/source versions, baseline or reason unavailable, failure cases. |
| Validated | The result is supported by adequate evidence within an explicitly bounded scope. | Claim scope, evidence level, reproducibility, independent review status, assumptions, limitations, and linked artifacts. |
| Archived | Work is retained for traceability but is not actively progressing. This includes completed but inconclusive, contradicted, abandoned, or superseded investigations. | Outcome, reason for closure, and links to artifacts/related work. |
| Rejected | The proposal is closed because it is out of scope, unsafe, duplicative, or lacks a viable investigation path. | A concise reason; do not erase the history. |

Validation is a scoped evidence judgment, never a universal or permanent truth label. An investigation may end with a contradictory or inconclusive result and be archived without being marked Validated; the negative result remains part of the research record.

## Core integration lifecycle (independent axis)

| State | Meaning |
|---|---|
| Not assessed | Core suitability has not yet been reviewed. |
| Deferred | The work may be useful later, but dependencies, capacity, or evidence are not ready. |
| Not suitable | The result is retained in Frontier but should not enter Core. |
| Integration-ready | Contracts, ownership, compatibility, security, tests, and migration impact have been reviewed. |
| Integrated | The reviewed change has merged and its Core record/version or code reference is linked. |

A proposal can be **validated** and **not suitable** for Core. A proposal can be **integration-ready** as an engineering change without claiming scientific novelty. Integration-ready is not a promise to merge; repository maintainers retain final review authority.

## Review events and traceability

Every meaningful state change should remain visible in GitHub history or a versioned decision document. Record reviewer, rationale, date, linked evidence, and next action. Do not edit away prior contradictory evidence or negative results. Correct a record by adding a new event or version with a clear explanation.

## Contribution quality

Assess the quality of the work, not the number of comments or commits. Reviewers should consider, where applicable:

- novelty relative to known work;
- clarity and boundedness of the claim;
- methodological validity and provenance;
- baseline quality or a reason for its absence;
- reproducibility and negative/failure analysis;
- independent evidence and limits of generalization;
- compatibility with current Core contracts;
- safety, maintenance cost, and rollback.

These dimensions are domain- and task-dependent. They are review prompts, not a universal numeric score.
