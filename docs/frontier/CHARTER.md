# OPTIC Open Frontier Charter

## Purpose

OPTIC Open Frontier is the repository's open participation and research process. It is not a second cognitive core, a second scientific knowledge database, a recruitment funnel, or a separate web platform.

Its purpose is to attract useful contributions from researchers, engineers, domain experts, and technical writers while helping OPTIC improve through reviewable research and engineering work.

**Operating principle: freedom to propose and experiment; rigor in evidence, review, and acceptance.**

## Two contribution tracks

### Project Track

Improves the maintainable OPTIC project: implementation, architecture, tests, security, packaging, documentation, examples, and contributor experience.

### Frontier Track

Explores questions and methods that may expand scientific understanding or cognitive capability: research questions, hypotheses, mathematical formulations, experimental designs, negative results, domain analyses, and cross-domain proposals.

### Hybrid contributions

Connect a scientific or methodological result to a concrete OPTIC capability. A hybrid contribution must show both the scientific/experimental basis and the engineering contract it would change or extend.

The tracks are independently reviewable. A valuable scientific result does not have to enter Core, and a useful engineering contribution does not have to claim a scientific discovery.

## Four gateways

- **Research Gateway:** propose a question, hypothesis, paper analysis, model, experiment, replication, or negative result.
- **Engineering Gateway:** propose a bug fix, capability, architecture improvement, test, security change, or integration.
- **Domain Expert Gateway:** identify a domain-specific assumption, missing variable, invalid inference, measurement issue, or useful source.
- **Documentation Gateway:** improve architecture explanations, scientific traceability, operational instructions, and contributor onboarding.

Use the matching GitHub Issue form or an existing issue type. GitHub Discussions should be enabled by maintainers for open-ended questions and collaborative exploration; the repository remains the canonical entry point.

## Investigation and integration are separate decisions

A proposal may be scientifically interesting and worth investigating without being suitable for Core. Conversely, an engineering improvement may be suitable for Core without establishing a new scientific claim.

Reviewers must record two independent outcomes:

1. **Research outcome:** proposed, accepted for investigation, experimental, validated within a stated scope, archived with an explicit outcome (including contested, contradicted, inconclusive, abandoned, or superseded), or rejected with a recorded reason.
2. **Core integration outcome:** not assessed, deferred, not suitable, integration-ready, or integrated.

The words *validated* and *integrated* must never be treated as synonyms. A validated result can remain outside Core indefinitely; that is not a failed contribution.

## Two levels of proposal

An initial proposal should be low-friction: problem or question, proposed idea, motivation, and why it may matter. References and prior work are useful but do not have to be complete at this stage.

An experimental proposal adds a formal statement, method, baseline or explanation of why no baseline exists, initial failure analysis, measurable outcome, and reproducibility details appropriate to the domain. Absence of a baseline must be disclosed, not treated as an automatic rejection.

## Review and acceptance

- Popularity, stars, reactions, and contribution counts are not evidence of scientific merit.
- No fixed points, score, or activity leaderboard is used.
- Negative and inconclusive results are valuable when the method and limitations are reported honestly.
- External text, data, repositories, attachments, and model-generated content are untrusted inputs.
- No automated model decision can approve a scientific claim or merge code.
- Core changes still require pull-request review, tests, security review where relevant, and compatibility assessment.
- A proposed challenge must identify the exact current Core contracts and test surfaces it affects. Roadmap labels alone are not sufficient challenge specifications.
- Target triage is 72 hours and target first PR review is 7 days; these are service goals, not guarantees. Maintainers should state exceptions when capacity or scope prevents them.
- A new Challenge should not be published unless at least two reviewers are available. Pause new Challenges when that review capacity is unavailable.
- Challenge timelines and success/failure criteria must be published before the work begins.

## Attribution and participant safety

Contributors retain their rights under the repository license. A contribution must identify third-party sources and compatible licenses. Do not submit confidential, personal, or restricted data. Public participation is attributed by the contributor's chosen GitHub identity and public repository history. Do not publish a contributor's legal name, affiliation, contact details, or other identifying information outside what they have chosen to make public without explicit permission. Any acknowledgment beyond the public contribution record requires the contributor's agreement. An architecture decision co-authorship is not automatically scientific paper authorship; research-publication authorship requires a separate explicit agreement.

## Boundaries

The Core and Frontier ownership rules are specified in [BOUNDARIES.md](BOUNDARIES.md). The state model is specified in [LIFECYCLE.md](LIFECYCLE.md). Gateway guidance is in [GATEWAYS.md](GATEWAYS.md), and starter posts for the four anchor Issues are in [ANCHOR-ISSUES.md](ANCHOR-ISSUES.md).
