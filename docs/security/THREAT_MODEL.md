# OPTIC Threat Model

## Assets

- Provider credentials and GitHub tokens.
- Local memory and research snapshots.
- Repository integrity and release artifacts.
- User prompts and model responses.
- Research metadata and notification history.

## Trust boundaries

1. Model providers are external services. Their output is untrusted until validated.
2. arXiv/Crossref metadata and abstracts are untrusted text. They are displayed as text and never executed.
3. GitHub token is a privileged secret. The scheduled workflow receives only `contents: read` and `issues: write`.
4. Local JSON and SQLite databases are persistent state. Parse/schema failures must fail closed rather than silently reset data. SQLite journal/WAL files require the same filesystem permissions as the database.
5. Dream proposals are unverified candidates and are not durable facts.

## Threats and mitigations

| Threat | Mitigation | Remaining limitation |
|---|---|---|
| Prompt or abstract injection | Source text remains data; no retrieved code execution or automatic model action | A human can still be misled by source claims |
| Unsafe dashboard links | Research URLs are restricted to HTTP(S); DOM uses `textContent` | Users can still visit a malicious external HTTP(S) site knowingly |
| XML entity expansion | Reject DTD/entity declarations and cap response size | Standard-library parser hardening remains bounded by supported XML behavior |
| Oversized responses | 5 MB arXiv and 2 MB GitHub response caps | Provider-side rate limits can still interrupt a run |
| Token leakage | Environment-only token, least privilege, no token in reports/log output | Repository administrators must configure permissions safely |
| Duplicate notifications | Stable signal marker and GitHub search before issue creation | Search indexing can be eventually consistent; rare duplicates remain possible |
| Partial JSON write / concurrent memory merge | JSON uses same-directory temporary file and atomic replace; SQLite uses WAL, full synchronous durability, and `BEGIN IMMEDIATE` consolidation | JSON is single-writer; local SQLite is not a multi-host database and needs backup/restore operations |
| Adapter exception leakage | Generic public error result; exception details are reduced to types in agent results | Deployments must configure log access and retention |
| Audit journal failure around tool side effects | Tool intent is journaled before invocation; missing completion yields `outcome_unknown` and no blind retry | A process crash can still leave a started event without a completion; the journal is not a replay protocol |
| Unbounded working context | Count and character budgets | Character budget is not equivalent to model token count |

## Operational rules

- Never commit `.env`, tokens, credentials, personal data, or private research.
- Use fine-grained GitHub tokens and only grant Issues write when necessary.
- Do not grant the research workflow `contents: write`, `pull-requests: write`, or repository administration.
- Rotate any exposed secret immediately; deleting it from a later commit is insufficient.
- Do not execute downloaded papers, notebooks, repositories, or generated code.
- Report security vulnerabilities privately as described in `SECURITY.md`.
