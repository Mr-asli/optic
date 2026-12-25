# OPTIC Open Frontier — Four Anchor Issues

These are ready-to-publish starter posts for the repository's four contribution gateways. They are intentionally documentation, not pre-created issue numbers: a maintainer must create and pin the four Issues after the release is merged. Use the matching Issue form for new individual proposals; the anchor Issues explain how to participate.

## 1. Research Gateway

**Suggested title:** `OPTIC Open Frontier — Research Gateway: Questions, Hypotheses, and Replications`

**Body:**

OPTIC welcomes bounded scientific questions, literature analyses, mathematical formulations, experimental proposals, independent replications, and negative or inconclusive results.

To start, describe the uncertainty, why it matters, and the smallest useful investigation. State what is established, what is hypothesized, and what observation could count against the idea. A complete experimental baseline is not required for an initial proposal; disclose when one is unavailable.

Use the [Research Proposal Issue form](../../.github/ISSUE_TEMPLATE/frontier_research.yml) for a trackable submission. Research merit and suitability for integration into OPTIC Core are reviewed separately.

## 2. Engineering Gateway

**Suggested title:** `OPTIC Open Frontier — Engineering Gateway: Improve the OPTIC Core`

**Body:**

Help improve the real, tested engineering foundations of OPTIC: contracts, runtime, memory, scientific knowledge, adapters, research tooling, security, packaging, and documentation.

A useful engineering proposal identifies current behavior with exact file/API/test references, the failure or limitation, the smallest cohesive correction, compatibility and migration impact, and the tests that would prove the change. Do not propose a new module or abstraction without a demonstrated consumer.

Use the [Engineering Contribution Issue form](../../.github/ISSUE_TEMPLATE/frontier_engineering.yml). Changes to Core require a reviewed pull request and the repository's CI checks.

## 3. Domain Expert Gateway

**Suggested title:** `OPTIC Open Frontier — Domain Expert Gateway: Review Scientific Assumptions`

**Body:**

Domain specialists can help identify hidden assumptions, inappropriate measures, missing controls, boundary conditions, invalid inferences, and relevant literature across neuroscience, physics, mathematics, electromagnetism, molecular biology, complexity, and cognition.

State the exact claim or method being reviewed, its validity conditions, relevant sources, likely confounders, and a possible falsification or validation route. Separate accepted findings from interpretation and open questions.

Use the [Domain Expert Review Issue form](../../.github/ISSUE_TEMPLATE/frontier_domain_expert.yml). A review is not an endorsement of broader claims outside the stated scope.

## 4. Documentation Gateway

**Suggested title:** `OPTIC Open Frontier — Documentation Gateway: Make the Project Understandable and Reproducible`

**Body:**

Help new contributors understand the current architecture, implemented behavior, known limitations, research history, and opportunities for useful work.

Report inaccurate statements, missing implementation references, unclear setup steps, or gaps in reproducibility. Link the exact document and heading, and support proposed corrections with code, tests, source material, or standards where possible.

Use the [Documentation Contribution Issue form](../../.github/ISSUE_TEMPLATE/frontier_documentation.yml). Documentation must not promise behavior that code and tests do not establish.

## Maintainer launch checklist

1. Merge the reviewed release to the repository's default branch.
2. Enable GitHub Discussions and configure the categories in `GATEWAYS.md`.
3. Create and pin one Issue for each anchor post above; preserve the suggested titles and link the matching Issue form.
4. Check reviewer capacity. Do not publish a Challenge until at least two reviewers are available.
5. Review the first contributions and adjust process friction before launching broader Challenges.
