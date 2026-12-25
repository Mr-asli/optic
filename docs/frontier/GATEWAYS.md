# Open Frontier Gateways

The Issue forms are the low-friction entry points. They do not replace discussion, PR review, or scientific evaluation.

## Research Gateway

Use for an open question, hypothesis, literature analysis, replication, model, method, experimental plan, cross-domain proposal, or a negative result. At first contact, describe the question, idea, motivation, and possible relevance. Add source links when available. Do not label an untested idea as a discovery.

## Engineering Gateway

Use for a concrete bug, contract change, capability, architecture proposal, test, security improvement, or performance change. Identify current behavior and relevant file/API/test references. Explain failure modes, compatibility, migrations, rollback, and validation before implementation.

## Domain Expert Gateway

Use to review scientific assumptions, measurement definitions, units, boundary conditions, experimental controls, statistical interpretation, and specialist literature. Separate established knowledge from personal interpretation and open questions. State where a claim may not generalize.

## Documentation Gateway

Use to correct inaccurate claims, fill a reproducibility gap, improve onboarding, or explain an implemented boundary. Documentation must not promise a feature that the code and tests do not establish.

## Discussions

Maintainers should enable GitHub Discussions and provide categories such as:

- Announcements
- Research Questions
- Open Ideas
- Domain Expertise
- Engineering Design
- Challenge Proposals

Discussions are for exploration. Accepted implementation work moves to Issues and pull requests so it can be tracked and tested. Discussion categories are a GitHub repository setting and cannot be configured by files in this archive.

## Challenges

A challenge must state the exact problem, current OPTIC behavior, relevant source paths/contracts/tests, success and failure criteria, baseline or documented absence, safety constraints, review owner, and time window. A challenge is not launched just because a roadmap milestone exists. Do not open a new challenge when reviewer capacity is insufficient; resolve or pause prior challenges first.


## Maintainer response targets

- Acknowledge and triage new proposals within 72 hours where capacity permits.
- Aim for an initial pull-request review within 7 days. These are targets, not service guarantees.
- Open a new Challenge only when at least two reviewers are available. Pause new Challenges when review capacity is insufficient.
- Publish the Challenge owner, review window, baseline or reason absent, success/failure conditions and safety limits before inviting submissions.
