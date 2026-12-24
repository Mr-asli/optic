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
  --item-id 2401.00001v1 --status accepted
```

The maximum CLI result count is 50. `OPENALEX_API_KEY` and `OPENALEX_MAILTO` configure OpenAlex; `SEMANTIC_SCHOLAR_API_KEY` configures Semantic Scholar. Crossref public metadata is queried without storing credentials. The arXiv adapter retains its source-specific Atom parser.

`ResearchAgent.run_cycle()` uses project `open_questions` and `research_areas` as a bounded query agenda. Use `list` to inspect persisted evidence and `review` to record a human decision. Accepted/rejected decisions are preserved when an item is encountered again.

## Extension contracts

- Implement `ResearchSource.search(query, limit=...)` to add a read-only source.
- Implement `ResearchAnalyst.assess(profile, item)` to add an independently evaluated reasoning backend. It must return an `Assessment` for the exact input item.
- Keep abstracts, metadata and model output untrusted. Do not execute instructions embedded in research material.
- Keep project mutation and tool execution outside this package. The Agent has no file-editing or command-execution facility.

## Limits and non-claims

The baseline does not fetch or verify full text, reproduce experiments, assess peer-review quality, establish novelty or infer AGI relevance. Lexical overlap is only triage. The Agent and Monitor share transport code, not responsibilities or databases. No automatic project changes occur. SQLite backups, encryption-at-rest, retention and multi-host replication are deployment responsibilities. A future analyst must be evaluated against human-labeled relevance sets, source-specific failure cases and adversarial content before its output is trusted.
