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

## OPTIC 0.5.x additional boundaries

### Ollama and provider endpoints

The Ollama adapter uses the native non-streaming API, validates JSON response structure, bounds request bytes, response bytes and timeout, and does not retry generation calls. Remote endpoints require HTTPS. An optional Ollama Cloud key is attached only for the official `ollama.com` host; other custom HTTPS endpoints are unauthenticated by this adapter and must be protected by the deployment. The OpenAI-compatible adapter likewise requires HTTPS for remote endpoints and bounds request/response sizes. A provider endpoint is a trusted configuration input; operators must not point it at an untrusted service.

### Scholarly metadata ingestion

`optic_research_common` requests are restricted to the approved Crossref, OpenAlex and Semantic Scholar HTTPS hostnames. Redirects are not followed. Requests use bounded timeouts, response size caps and limited retries for transient responses; API keys are held only in process configuration and are never added to snapshots. Research content is untrusted data. No adapter executes embedded code or instructions. The arXiv adapter uses its source-specific parser and the same untrusted-data policy.

### Scientific knowledge and epistemic promotion

Scientific knowledge is persisted separately from episodic memory. SQLite foreign keys and payload digests protect relationships and detect payload corruption. Optimistic version checks prevent stale updates. Append-only record snapshots preserve every post-migration committed version. Evidence, experiment designs and experiment results cannot be rewritten under an existing ID. Claims, hypotheses, relationships and scientific models cannot be promoted merely by constructing a dataclass with a confident status; explicit review transitions require reviewer/rationale and evidence gates. Negative and mixed results are retained. The gates are engineering safeguards, not proof that source evidence is methodologically sound.

### Mathematical expression processing

The mathematics module parses a restricted Python AST grammar and interprets only whitelisted scalar arithmetic and functions. It does not call `eval`, `exec`, import modules, access attributes, or expose arbitrary Python execution. Expression length, node count, nesting, names and exponent size are bounded.

### Cognitive operators

The operator registry dispatches only exact registered names to host-supplied callables. JSON payload sizes and required fields are checked. Handlers are trusted application code; they must not be dynamically registered from untrusted research or model output. The allow-list is not a sandbox for arbitrary Python.

### Controlled improvement

The improvement workflow records candidate artifact references and externally generated evaluation evidence. It checks baseline/candidate metrics, run/sample counts, generalization, robustness, failure counts, security, compatibility and tests. Capability promotion requires explicit human authorization and rollback metadata. It does not execute candidate code, alter production source or deploy autonomously. The evaluation contract cannot prove that a supplied evaluator is honest; candidate artifacts and experiment provenance must be independently reviewed.

### Research Agent review history

Human status decisions are appended to a dedicated SQLite review-event table with prior/new status, reviewer, rationale and timestamp. Schema 1 → 2 migration preserves existing research items but cannot invent review history that was not recorded by the old schema.

### Persistent monitor state

The Monitor's SQLite change tracker stores bibliographic metadata, fingerprints and event history. CI caches its state between scheduled runs; the cache is temporary and is not permanent research storage. Snapshots and dashboards may contain public research metadata but must not contain tokens, private source documents or local secrets. Issue publishing uses a separate workflow job with `issues: write`; discovery has read-only repository permission. Downloaded artifacts are revalidated before the token-bearing publisher steps execute. External titles, abstracts, authors, sources and relevance labels are escaped as inert Markdown text and notification mentions are neutralized. All third-party Actions are pinned to verified full commit SHAs, and checkout steps disable persisted credentials.

### Remaining risks

The code does not provide database encryption-at-rest, multi-host replication, sandboxing for arbitrary tool handlers, hard cancellation of in-process tools, a cryptographically signed evaluation attestation system or automatic secret rotation. Evidence status transitions still require coordination by a single review writer when evidence is concurrently ingested from independent processes; deployments should serialize ingestion and review decisions. Deployments must apply filesystem permissions, OS/container isolation, credential scope, retention and backup policies appropriate to their environment.
