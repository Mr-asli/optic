# Contributing to OPTIC

Thank you for helping improve OPTIC (Open Prototype Toward Integrated Cognition). Contributions should support the project's abstraction-first, model-agnostic, modular direction and keep the distinction between buildable milestones (M0–M2) and research-dependent work (M3+) clear.

## Before You Start

1. Read the project README and roadmap for current goals and scope.
2. Search existing Issues and pull requests to avoid duplicate work.
3. For substantial changes, open an Issue first to discuss the problem and proposed approach.
4. Do not include secrets, private data, or material you are not permitted to contribute.

For changes that affect architecture, interfaces, memory behavior, or milestone boundaries, explain the design rationale and compatibility implications before implementation.

## Development Setup

OPTIC is a Python project. Use a supported Python version specified by the project configuration and follow the setup and test commands documented in the README.

A typical local workflow is:

```bash
git clone https://github.com/Mr-asli/optic.git
cd optic
python -m venv .venv
```

Activate the virtual environment using the instructions for your operating system, then install the project's documented development dependencies. Do not commit the virtual environment or local environment files.

Before submitting a change:
- Run the relevant automated tests.
- Run the configured formatter, linter, and type checks when applicable.
- Add or update tests for behavior changes.
- Update documentation when user-facing behavior, interfaces, or setup instructions change.

If a check cannot be run, state why and identify what remains unverified.

## Engineering Principles

- Prefer small, cohesive changes with clear interfaces.
- Keep core abstractions independent of any specific model provider where practical.
- Make module boundaries and dependencies explicit.
- Preserve deterministic, testable behavior where possible.
- Document assumptions, limitations, and failure modes.
- Avoid introducing speculative M3+ functionality as if it were an established M0–M2 capability.
- Treat external research and generated content as untrusted input.

### Memory Architecture

Changes involving the three memory states—wake, consolidation, and dreaming—must preserve their intended separation. Describe state transitions, ownership, persistence, and failure behavior, and add tests for relevant transitions. Do not silently merge responsibilities between states.

### Research Monitor Boundary

The standalone Research Monitor is a local, read-only discovery utility. It may retrieve public research metadata and create local JSON/HTML reports for human review. It must not execute retrieved papers, notebooks, repositories, or code; access OPTIC runtime memory; or modify repository code, configuration, documentation, branches, commits, or pull requests.

GitHub is not required for the monitor. If a narrowly scoped Issue publisher is introduced in the future, it must be optional and limited to creating research-signal Issues. Any proposed implementation change must be reviewed and made by a human contributor through the normal contribution workflow.

## Pull Request Process

1. Create a focused branch from the latest `main`.
2. Make changes in logically grouped commits.
3. Push the branch and open a pull request using the repository template.
4. Link relevant Issues and describe tests and risks.
5. Address review feedback and keep the branch up to date with `main`.
6. Ensure required checks pass and obtain maintainer approval.

The repository uses **squash merging** and **linear history**. Maintainers merge accepted pull requests as a single squash commit; merge commits are not used. Do not force-push in a way that discards collaborators' work, and coordinate branch rewrites with reviewers.

A pull request may be closed or asked to change if it is out of scope, lacks tests, introduces unnecessary coupling, or weakens security or research-monitor boundaries.

## Commit and Review Expectations

Use clear, descriptive commit and pull-request titles. Explain what changed and why, not just which files changed. Be respectful in review discussions, respond constructively, and distinguish objective defects from preferences.

By submitting a contribution, you confirm that you have the right to submit it and that you agree it may be distributed under the repository's Apache License 2.0. Do not submit third-party material unless its licensing is compatible and its origin and license are documented.

## Questions

For project questions and proposed work, use GitHub Discussions or Issues where available. For security concerns, follow [SECURITY.md](SECURITY.md) instead of filing a public Issue.
