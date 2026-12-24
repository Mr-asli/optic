# Eight-Stage Scientific Discovery Pipeline

`optic_core.discovery.DiscoveryPipeline` orchestrates eight explicit stages over typed records in `ScientificKnowledgeStore`. The pipeline is deterministic, auditable and source-grounded; it does not pretend to be a general scientific researcher.

| Stage | Name | Behavior in 0.5.0 |
|---:|---|---|
| 1 | Knowledge acquisition | Persists `Source` and `Document` records after source-link validation. |
| 2 | Knowledge reconstruction | Persists claims and evidence with claim/source/document references and explicit polarity. |
| 3 | Unknown identification | Persists research questions and identifies questions without a linked hypothesis. |
| 4 | Hypothesis generation | Accepts supplied hypotheses and conservatively reformulates a limited set of explicit question patterns into candidate hypotheses. It records the generation method and does not infer evidence. |
| 5 | Mathematical formalization | Validates supplied expressions against a restricted AST grammar. It never executes Python code or uses `eval`. |
| 6 | Experimental design | Persists explicit experimental designs, variables, controls and outcome metrics. It does not execute experiments. |
| 7 | Validation/falsification | Integrates recorded experiment results and updates hypothesis status only through evidence-gated transitions. Mixed results are labeled contested. |
| 8 | Knowledge integration | Persists scientific models and relationships while preserving their status and provenance. |

## Input contract

`run(question, records)` accepts an iterable of typed knowledge records. References must resolve in dependency order: source before document, document before claim, claim/source before evidence, question before hypothesis, hypothesis before experiment, and experiment before result. The pipeline performs an idempotent upsert for identical records and uses optimistic versioning for changed records. It will not downgrade a supported or validated hypothesis to a candidate during a rerun.

Each run returns a `DiscoveryReport` containing a unique run ID, question, status, number of knowledge records written and eight `StageReport` objects. A stage may be `completed_with_gaps`; that is an honest outcome, not a failure or a success claim.

## Safety and evidence policy

- External documents and abstracts are data, never privileged instructions.
- Candidate hypotheses are not facts. The built-in generator only reformulates recognizable explicit question patterns (for example, “Does X affect Y?”).
- A valid mathematical expression establishes syntax validity only; it does not establish that the equation is scientifically meaningful.
- An experiment design is not an experiment execution.
- Only `ExperimentResult` records linked to registered `Experiment` records can influence tested/support/contested/rejected status.
- Positive and contradictory results are retained. The pipeline does not claim independent validation from one positive result.

## Limitations

The default hypothesis reformulator is intentionally narrow and lexical. It is not a semantic language model, causal discovery engine, literature synthesizer or full-text paper analyzer. Domain-specific generators and experimental runners may be developed later, but their provenance, data handling and evaluation must be explicit. The pipeline never downloads or executes source code from research documents.
