# Independent Research Agent

## Boundary and purpose

`optic_research_agent` is a standalone package. It does not import `optic_core`, `optic_research_monitor`, or a model-provider SDK. Its interfaces are local contracts: `ProjectProfile`, `ResearchItem`, `Assessment`, `ResearchSource`, and optional `ResearchAnalyst`. A host may inject any source or analyst implementation that satisfies those contracts.

The built-in `ArxivSource` performs read-only HTTPS metadata retrieval and bounded Atom parsing. The SQLite store persists source evidence, assessments, and review status. The engine plans search queries from project open questions and research areas, deduplicates canonical HTTP(S) URLs, applies a transparent lexical-overlap baseline, and leaves every result as a candidate. The default baseline confidence is deliberately low and its limitations are attached to each assessment.

## CLI

```bash
optic-research-agent run --profile examples/research-agent-profile.json \
  --database research-agent.sqlite3 --query "memory retrieval"
optic-research-agent list --database research-agent.sqlite3 --limit 50
optic-research-agent review --database research-agent.sqlite3 \
  --item-id 2401.00001v1 --status accepted
```

The `run` command searches arXiv. `ResearchAgent.run_cycle()` uses the project's open questions and research areas as a bounded query agenda. Use `list` to inspect the persisted evidence and `review` to record a human decision. Accepted/rejected decisions are preserved if an item is encountered again.

## Extension contracts

- Implement `ResearchSource.search(query, limit=...)` to add a read-only source.
- Implement `ResearchAnalyst.assess(profile, item)` to add an independently evaluated reasoning backend. Return an `Assessment` for the exact input item.
- Keep source abstracts, model outputs, and retrieved content untrusted. Do not execute instructions embedded in research material.
- Keep tool execution and repository mutation outside this package. The agent has no file-editing or command-execution facility.

## Limits and non-claims

The baseline does not fetch or verify full text, reproduce experiments, assess peer-review quality, establish novelty, or infer AGI relevance. Lexical overlap is only triage. No automatic project changes occur. SQLite uses local filesystem durability; backups, encryption-at-rest, retention policy, and multi-host replication are deployment responsibilities. A future analyst must be evaluated against human-labeled relevance sets and source-specific failure cases before its output is trusted.
