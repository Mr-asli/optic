# Scientific Knowledge Schema

OPTIC 0.6.5 maintains a typed, provenance-aware scientific knowledge store in `optic_core.knowledge`. Its SQLite schema is independent from episodic memory and independent from the stores owned by Research Agent and Research Monitor.

## Record types

| Record | Purpose | Required references or content |
|---|---|---|
| `Source` | Bibliographic or dataset origin | URI, title, source type, publisher/date/license when known |
| `Document` | Normalized paper, report or dataset metadata | Source ID, title, abstract, optional content digest/location |
| `Claim` | One source-grounded proposition | Document ID, text, domain, epistemic status and bounded confidence |
| `Evidence` | Support, contradiction or qualification for a claim | Claim ID, evidence Source ID, optional evidence Document ID, polarity, type, excerpt/locator and strength |
| `ResearchQuestion` | Explicit open or investigated question | Question text, domain and lifecycle status |
| `Hypothesis` | Candidate proposition derived from a question | Question ID, statement, rationale, optional equations and epistemic status |
| `Experiment` | Preregistered or documented test design | Hypothesis ID, protocol, variables, controls and outcome metric |
| `ExperimentResult` | Recorded outcome of an experiment | Experiment ID, outcome, observed result and optional measured value/uncertainty/replicate ID |
| `ScientificModel` | Formal domain model | Domain, formulation, assumptions, limitations and evidence links |
| `Relationship` | Candidate or evidenced relation between knowledge records | Subject/object IDs, predicate, confidence and evidence links |

Every record has a stable `record_id`, ISO timestamp, version, and recursively frozen JSON metadata. The `strength` on Evidence and `confidence` on Claim are bounded numeric fields, not calibrated probabilities or cross-domain quality measures. SQLite payloads carry SHA-256 digests. Schema version 3 maintains an append-only `knowledge_record_versions` table containing each committed payload version, digest, commit time, actor, and change reason. `version_history(record_id)` remains backward-compatible and returns verified record snapshots; `version_entries(record_id)` additionally exposes the recorded time, digest, actor, and reason. Schema 1 and 2 databases migrate transactionally. Schema 1 did not retain version history, so only its current payload can be preserved as a migration-time baseline; its historical commit time and actor remain unknown. Schema 2 current and historical payload digests are verified before migration; timestamps and payloads are preserved, while its missing actor/reason are marked as unavailable. Cross-record links are stored with foreign-key checks. Updates use optimistic concurrency: an existing mutable record must be updated with its current `expected_version`. New Evidence records are automatically pinned to the exact Claim and Source versions current at commit time. A commit that omits an actor or reason records `unspecified` explicitly; schema 2 migration records that historical actor and reason were not captured. An Evidence may cite a different source from the document on which its Claim was originally recorded; when the Evidence has a specific full-text `Document`, the caller supplies that `document_id` and the store pins its exact version after verifying that it belongs to the Evidence source. Without a specific evidence document, the document pin remains absent rather than incorrectly inheriting the Claim's source document. Existing legacy Evidence records remain explicitly unpinned when historical versions cannot be recovered; the migration does not guess. Evidence, experiment designs and experiment results are immutable under an existing ID; revised evidence or designs require new IDs so previously reviewed conclusions retain their provenance.

## Epistemic states and promotion

The store differentiates candidates from supported, contested, rejected and validated material. It never silently upgrades a record merely because a caller creates a dataclass with a more confident status.

- Claims begin as `unverified`; `transition_claim` requires source-linked evidence and records a reviewer and rationale.
- Hypotheses begin as `candidate`. `formalized` requires at least one valid expression in OPTIC's safe mathematical grammar. `tested` requires recorded experiment results. `supported` requires supporting results and no recorded contradictions. `contested` requires both positive and negative results. `validated` requires positive results across at least two experiment IDs with distinct replicate IDs and no recorded contradictions. `rejected` requires contradictory results without a recorded positive result.
- Scientific models and relationships keep evidence IDs. `validated` requires at least two supporting evidence records from different source IDs and no recorded contradiction.
- Negative and inconclusive results remain stored. A contested result is not resolved by discarding one side.

These policies are explicit engineering gates, not a universal definition of scientific truth. Reviewers remain responsible for assessing design quality, independence, measurement validity, bias and reproducibility.

## Storage behavior

`ScientificKnowledgeStore` initializes a SQLite database with foreign keys, WAL journaling, full synchronous durability, schema version metadata, a bounded 1 MB record payload, query pagination, digest verification and `PRAGMA integrity_check` support. It does not silently migrate an unknown schema. The knowledge schema is versioned independently from runtime memory. Claim and hypothesis review status is an assessment made at a recorded review time; newly ingested evidence does not silently rewrite that historical decision and requires a new review transition.

Before opening an existing schema 1 or 2 database with v0.6.5, create a verified backup. The migration runs inside one SQLite transaction and preserves the existing payload and version rows; a failure rolls the transaction back. There is no automatic schema 3 → schema 2 downgrade. To roll back a release, stop all writers and restore the pre-upgrade database backup, including a consistent SQLite backup of WAL-backed data. Do not restore an older application against a schema 3 database without first restoring that backup.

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

# Supply an audit actor and reason when changing a mutable record.
updated = store.put(
    Source(record_id=source.record_id, created_at=source.created_at,
           version=source.version, uri=source.uri, title="Corrected example",
           source_type=source.source_type),
    expected_version=source.version,
    recorded_by="maintainer-handle",
    change_reason="Corrected bibliographic metadata from the publisher record.",
)
for entry in store.version_entries(source.record_id):
    print(entry.record.version, entry.recorded_at, entry.recorded_by, entry.change_reason)
```

## Limitations

The Hypothesis enum and its evidence gates are retained for compatibility in this release. They are not yet a fully specified transition graph, and the `validated` gate is a software acceptance rule, not proof of independent scientific replication. Experiment variables and controls remain descriptive strings; full machine-readable experimental datasets, domain-specific statistical evidence, and structured claim-scope semantics remain future work.

The store is a provenance and lifecycle foundation. It does not determine truth, infer statistical significance, retrieve full texts, resolve semantic contradictions automatically, or certify scientific independence. Those judgments require domain-specific validation and human review.
