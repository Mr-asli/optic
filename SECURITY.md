# Security Policy

## Supported Versions

OPTIC is under active development. Security fixes are applied to the latest version on the `main` branch. Older commits and unofficial forks may not receive security updates.

## Reporting a Vulnerability

Please do not report exploitable vulnerabilities in public GitHub Issues, discussions, or pull requests.

Use GitHub's **Private vulnerability reporting** feature on this repository, if enabled, to submit a confidential report. If private reporting is unavailable, contact the repository maintainers through a private channel listed in the repository's GitHub security information. Do not include exploit details in a public post while seeking that channel.

A useful report includes:
- A concise description and potential impact.
- Affected commit, version, component, and environment.
- Reproduction steps or a minimal proof of concept, where safe to provide.
- Any known mitigations.

Please allow maintainers reasonable time to validate the report, assess impact, and prepare a fix before public disclosure. We will acknowledge reports as promptly as practical and coordinate disclosure with the reporter.

## Scope and Safe Harbor

This policy covers security issues in OPTIC's source code, configuration, and project-operated infrastructure. Do not access, modify, or disrupt systems or data that you do not own or have explicit permission to test. Avoid privacy violations, data destruction, service degradation, and tests that affect other users.

Good-faith security research conducted within these boundaries is appreciated. This policy does not grant permission to test third-party services or dependencies outside their own published policies.

## Secrets and Sensitive Data

Never commit credentials, API keys, tokens, private keys, personal data, or production configuration. If a secret is exposed, revoke or rotate it immediately; removing it from a later commit does not make it safe.

## Automated research workflow permissions

The scheduled Research Monitor workflow requires only `contents: read` and `issues: write`. It must not receive `contents: write`, `pull-requests: write`, or administration permissions. Its GitHub token is used only to create research notification Issues. Do not replace this with a broad personal access token.

The monitor treats external titles and abstracts as untrusted data. It does not execute external content or grant model output repository write access.
