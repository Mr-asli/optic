# Independent Research Agent

## Boundary and purpose

`optic_research_agent` is a standalone research workflow. It owns its project profile, query agenda, source interface, assessment pipeline, SQLite research store and human-review states. It does not import `optic_core` or `optic_research_monitor`. It imports `optic_research_common` only for shared read-only bibliographic transport and normalized Crossref/OpenAlex/Semantic Scholar records. Agent-specific assessment policy and persistence remain independent from Monitor scoring and snapshots.

The default relevance baseline uses transparent lexical overlap and deliberately low confidence. It is triage, not scientific reasoning, novelty verification or truth assessment.

## CLI

```bash
optic-research-agent run --profile examples/research-agent-profile.json \
  --database research-agent.sqlite3 --source arxiv \
  --query "memory retrieval" --limit 20 --timeout 20

# Other source choices:
optic-research-agent run --profile examples/research-agent-profile.json \
  --database research-agent.sqlite3 --source crossref --query "memory retrieval"
optic-research-agent run --profile examples/research-agent-profile.json \
  --database research-agent.sqlite3 --source openalex --query "memory retrieval"
optic-research-agent run --profile examples/research-agent-profile.json \
  --database research-agent.sqlite3 --source semantic-scholar --query "memory retrieval"

optic-research-agent list --database research-agent.sqlite3 --limit 50
optic-research-agent review --database research-agent.sqlite3 \
  --item-id 2401.00001v1 --status accepted \
  --reviewer "your-handle" --rationale "Reviewed the method and limitations."

# Search the profile's open questions and research areas in one bounded cycle.
optic-research-agent cycle --profile examples/research-agent-profile.json \
  --database research-agent.sqlite3 --source arxiv \
  --max-queries 10 --limit 20 --output research-cycle.json
```

The maximum CLI result count is 50. For an agenda cycle, `--max-queries` is bounded from 1 to 50 and `--limit` is bounded from 1 to 50 per query. `OPENALEX_API_KEY` and `OPENALEX_MAILTO` configure OpenAlex; `SEMANTIC_SCHOLAR_API_KEY` configures Semantic Scholar. Crossref public metadata is queried without storing credentials. The arXiv adapter retains its source-specific Atom parser and enforces a within-process minimum three-second gap between completed API requests, serializing requests from multiple adapter instances in the same process. Do not run multiple OPTIC processes or hosts behind one shared egress address without coordinating their request schedule; this in-process limiter cannot coordinate across machines.

`ResearchAgent.run_cycle()` and the `cycle` CLI use project `open_questions` and `research_areas` as a bounded query agenda. Natural-language arXiv queries are wrapped as literal all-field phrase searches; explicit arXiv field/boolean expressions remain unchanged. The command writes a schema-versioned JSON result atomically when `--output` is supplied. Use `list` to inspect persisted assessments and `review` to record a human decision. Supplying `--reviewer` and `--rationale` is strongly recommended; legacy calls remain accepted but are recorded as unspecified when those values are omitted. Accepted/rejected decisions are preserved when an item is encountered again in the same database.

The scheduled workflow `.github/workflows/research-agent.yml` runs read-only arXiv cycles and uploads the result plus that run's SQLite review database as a 30-day artifact. It has no Issue-write permission and does not publish to the repository. GitHub-hosted runners are ephemeral: this per-run database is not automatically merged with later runs, so it is an execution artifact rather than a durable cross-run research archive. Download and preserve artifacts or use a controlled persistent deployment when long-term history is required.

## Extension contracts

- Implement `ResearchSource.search(query, limit=...)` to add a read-only source.
- Implement `ResearchAnalyst.assess(profile, item)` to add an independently evaluated reasoning backend. It must return an `Assessment` for the exact input item.
- Keep abstracts, metadata and model output untrusted. Do not execute instructions embedded in research material.
- Keep project mutation and tool execution outside this package. The Agent has no file-editing or command-execution facility.

## Limits and non-claims

The baseline does not fetch or verify full text, reproduce experiments, assess peer-review quality, establish novelty or infer AGI relevance. Lexical overlap is only triage. The Agent and Monitor share transport code, not responsibilities or databases. No automatic project changes occur. SQLite backups, encryption-at-rest, retention and multi-host replication are deployment responsibilities. A future analyst must be evaluated against human-labeled relevance sets, source-specific failure cases and adversarial content before its output is trusted.


## URL identity and source provenance

Research Agent retains the exact URL supplied by a source as evidence provenance. A
shared canonicalization policy is used only to establish URL identity for deduplication,
conflict detection, and repository comparisons; it does not replace the source URL in
newly gathered evidence. The existing policy lowercases the scheme and network location,
removes trailing slashes from the path, and removes the fragment while preserving the
query string.

Candidate records may be refreshed with a canonically equivalent URL representation.
For records in `reviewed`, `accepted`, `rejected`, or `deferred` status, a URL-only
canonical-equivalent update is a strict no-op: the stored payload, assessment, status,
`updated_at`, and review-event history remain unchanged. A URL with a different canonical
identity is rejected transactionally. The Research Agent store remains at schema version 2;
this URL identity correction does not require a database migration.
