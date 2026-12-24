# Scientific Knowledge Schema

OPTIC 0.5.1 maintains a typed, provenance-aware scientific knowledge store in `optic_core.knowledge`. Its SQLite schema is independent from episodic memory and independent from the stores owned by Research Agent and Research Monitor.

## Record types

| Record | Purpose | Required references or content |
|---|---|---|
| `Source` | Bibliographic or dataset origin | URI, title, source type, publisher/date/license when known |
| `Document` | Normalized paper, report or dataset metadata | Source ID, title, abstract, optional content digest/location |
| `Claim` | One source-grounded proposition | Document ID, text, domain, epistemic status and bounded confidence |
| `Evidence` | Support, contradiction or qualification for a claim | Claim ID, Source ID, polarity, type, excerpt/locator and strength |
| `ResearchQuestion` | Explicit open or investigated question | Question text, domain and lifecycle status |
| `Hypothesis` | Candidate proposition derived from a question | Question ID, statement, rationale, optional equations and epistemic status |
| `Experiment` | Preregistered or documented test design | Hypothesis ID, protocol, variables, controls and outcome metric |
| `ExperimentResult` | Recorded outcome of an experiment | Experiment ID, outcome, observed result and optional measured value/uncertainty/replicate ID |
| `ScientificModel` | Formal domain model | Domain, formulation, assumptions, limitations and evidence links |
| `Relationship` | Candidate or evidenced relation between knowledge records | Subject/object IDs, predicate, confidence and evidence links |

Every record has a stable `record_id`, ISO timestamp, version, and recursively frozen JSON metadata. SQLite payloads carry SHA-256 digests. Schema version 2 maintains an append-only `knowledge_record_versions` table containing each committed payload version and its digest; `version_history(record_id)` verifies and returns those snapshots oldest-first. The schema 1 → 2 migration preserves each existing current payload as its baseline version in a transaction. Historical versions not stored by schema 1 cannot be reconstructed. Cross-record links are stored with foreign-key checks. Updates use optimistic concurrency: an existing mutable record must be updated with its current `expected_version`. Evidence, experiment designs and experiment results are immutable under an existing ID; revised evidence or designs require new IDs so previously reviewed conclusions retain their provenance.

## Epistemic states and promotion

The store differentiates candidates from supported, contested, rejected and validated material. It never silently upgrades a record merely because a caller creates a dataclass with a more confident status.

- Claims begin as `unverified`; `transition_claim` requires source-linked evidence and records a reviewer and rationale.
- Hypotheses begin as `candidate`. `formalized` requires at least one valid expression in OPTIC's safe mathematical grammar. `tested` requires recorded experiment results. `supported` requires supporting results and no recorded contradictions. `contested` requires both positive and negative results. `validated` requires positive results across at least two experiment IDs with distinct replicate IDs and no recorded contradictions. `rejected` requires contradictory results without a recorded positive result.
- Scientific models and relationships keep evidence IDs. `validated` requires at least two supporting evidence records from different source IDs and no recorded contradiction.
- Negative and inconclusive results remain stored. A contested result is not resolved by discarding one side.

These policies are explicit engineering gates, not a universal definition of scientific truth. Reviewers remain responsible for assessing design quality, independence, measurement validity, bias and reproducibility.

## Storage behavior

`ScientificKnowledgeStore` initializes a SQLite database with foreign keys, WAL journaling, full synchronous durability, schema version metadata, a bounded 1 MB record payload, query pagination, digest verification and `PRAGMA integrity_check` support. It does not silently migrate an unknown schema. The knowledge schema is versioned independently from runtime memory. Claim and hypothesis review status is an assessment made at a recorded review time; newly ingested evidence does not silently rewrite that historical decision and requires a new review transition.

## Example

```python
from pathlib import Path
from optic_core.knowledge import Source, Document, Claim, ScientificKnowledgeStore

store = ScientificKnowledgeStore(Path("data/knowledge.sqlite3"))
source = store.put(Source(uri="https://example.org/paper", title="Example", source_type="article"))
document = store.put(Document(source_id=source.record_id, title="Example"))
claim = store.put(Claim(document_id=document.record_id,
                        text="A source-grounded claim.", domain="mathematics"))
print(store.get(claim.record_id))
```

## Limitations

The store is a provenance and lifecycle foundation. It does not determine truth, infer statistical significance, retrieve full texts, resolve semantic contradictions automatically, or certify scientific independence. Those judgments require domain-specific validation and human review.
