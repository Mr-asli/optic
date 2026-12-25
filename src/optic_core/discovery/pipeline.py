"""Eight-stage, provenance-aware scientific discovery pipeline.

The pipeline never invents evidence or runs experiments. It can conservatively
reformulate explicitly supplied research questions, validate mathematical syntax,
validate registered designs, and integrate actual recorded experiment results.
"""
from __future__ import annotations

from dataclasses import replace
from itertools import islice
import re
from typing import Iterable

from ..knowledge import (
    Claim, Document, Evidence, Experiment, ExperimentResult, Hypothesis,
    HypothesisStatus, KnowledgeRecord, Relationship, ResearchQuestion,
    ResultOutcome, ScientificModel, Source, ScientificKnowledgeStore,
)
from ..science.domains.mathematics import validate_expression
from .models import DiscoveryReport, StageReport


_RELATION_PATTERNS = (
    re.compile(r"^\s*does\s+(.+?)\s+(affect|increase|decrease|predict|cause|influence|improve|reduce)\s+(.+?)\??\s*$", re.I),
    re.compile(r"^\s*is\s+(.+?)\s+(?:associated\s+with|correlated\s+with)\s+(.+?)\??\s*$", re.I),
    re.compile(r"^\s*what\s+is\s+the\s+relationship\s+between\s+(.+?)\s+and\s+(.+?)\??\s*$", re.I),
)


class DiscoveryPipeline:
    """Run the eight named stages over explicitly supplied source-grounded records."""

    def __init__(self, store: ScientificKnowledgeStore) -> None:
        if not isinstance(store, ScientificKnowledgeStore):
            raise TypeError("store must be a ScientificKnowledgeStore")
        self.store = store

    def _persist(self, record: KnowledgeRecord) -> bool:
        """Idempotently create/update a record without downgrading verified hypotheses."""
        current = self.store.get(record.record_id)
        if current is None:
            self.store.put(record)
            return True
        if isinstance(current, Hypothesis) and isinstance(record, Hypothesis):
            if current.status != HypothesisStatus.CANDIDATE and record.status == HypothesisStatus.CANDIDATE:
                return False
            if "status_history" in current.metadata and "status_history" not in record.metadata:
                metadata = dict(record.metadata)
                metadata["status_history"] = current.metadata["status_history"]
                record = replace(record, metadata=metadata)
        from ..knowledge.models import record_to_dict
        old_data, new_data = record_to_dict(current), record_to_dict(record)
        old_data.pop("version", None)
        new_data.pop("version", None)
        if old_data == new_data:
            return False
        self.store.put(record, expected_version=current.version)
        return True

    @staticmethod
    def _generate_hypothesis(question: ResearchQuestion) -> Hypothesis | None:
        text = question.question.strip()
        statement = ""
        first = _RELATION_PATTERNS[0].match(text)
        second = _RELATION_PATTERNS[1].match(text)
        third = _RELATION_PATTERNS[2].match(text)
        if first:
            statement = f"{first.group(1).strip()} {first.group(2).lower()} {first.group(3).strip()}."
        elif second:
            statement = f"{second.group(1).strip()} is associated with {second.group(2).strip()}."
        elif third:
            statement = f"{third.group(1).strip()} is related to {third.group(2).strip()}."
        if not statement:
            return None
        return Hypothesis(
            question_id=question.record_id,
            statement=statement,
            rationale=("Conservative rule-based reformulation of the supplied research question. "
                       "This is a candidate statement only; no evidence or causal conclusion is implied."),
            status=HypothesisStatus.CANDIDATE,
            metadata={"generation_method": "bounded_question_reformulation", "source_question_id": question.record_id},
        )

    def run(self, question: str, records: Iterable[KnowledgeRecord]) -> DiscoveryReport:
        if not isinstance(question, str) or not question.strip() or len(question) > 10_000:
            raise ValueError("question must be non-empty text of at most 10000 characters")
        materialized = list(islice(iter(records), 10_001))
        if len(materialized) > 10_000 or any(not isinstance(item, KnowledgeRecord) for item in materialized):
            raise ValueError("records must contain at most 10000 KnowledgeRecord items")
        sources = [item for item in materialized if isinstance(item, Source)]
        documents = [item for item in materialized if isinstance(item, Document)]
        claims = [item for item in materialized if isinstance(item, Claim)]
        evidence_records = [item for item in materialized if isinstance(item, Evidence)]
        questions = [item for item in materialized if isinstance(item, ResearchQuestion)]
        hypotheses = [item for item in materialized if isinstance(item, Hypothesis)]
        experiments = [item for item in materialized if isinstance(item, Experiment)]
        experiment_results = [item for item in materialized if isinstance(item, ExperimentResult)]
        scientific_models = [item for item in materialized if isinstance(item, ScientificModel)]
        relationships = [item for item in materialized if isinstance(item, Relationship)]
        written = 0
        reports: list[StageReport] = []

        # 1. Knowledge acquisition: persist original sources and source documents.
        acquisition = [*sources, *documents]
        for item in acquisition:
            written += int(self._persist(item))
        reports.append(StageReport(1, "knowledge_acquisition", "completed", len(acquisition), len(acquisition),
                                   ("Source records and source-linked documents persisted with provenance.",)))

        # 2. Reconstruction: persist source-grounded claims and evidence.
        reconstruction = [*claims, *evidence_records]
        for item in reconstruction:
            written += int(self._persist(item))
        reports.append(StageReport(2, "knowledge_reconstruction", "completed", len(reconstruction), len(reconstruction),
                                   ("Claims and evidence retain document/source links and explicit polarity.",)))

        # 3. Unknown identification: persist questions and mark those not yet addressed.
        for item in questions:
            written += int(self._persist(item))
        existing_hypotheses = self.store.list(kind="hypothesis", limit=10_000)
        existing_question_ids = {item.question_id for item in existing_hypotheses if isinstance(item, Hypothesis)}
        supplied_question_ids = {item.question_id for item in hypotheses}
        unresolved = [item for item in questions
                      if item.record_id not in existing_question_ids and item.record_id not in supplied_question_ids]
        reports.append(StageReport(3, "unknown_identification", "completed_with_gaps" if unresolved else "completed",
                                   len(questions), len(unresolved), tuple(f"Open question without a linked hypothesis: {item.record_id}" for item in unresolved)))

        # 4. Hypothesis generation: accept explicit hypotheses or bounded, auditable reformulations.
        generated: list[Hypothesis] = list(hypotheses)
        known_hypotheses = {item.record_id for item in existing_hypotheses if isinstance(item, Hypothesis)}
        for item in questions:
            if item.record_id in existing_question_ids or item.record_id in supplied_question_ids:
                continue
            candidate = self._generate_hypothesis(item)
            if candidate is not None:
                generated.append(candidate)
        unique_generated: list[Hypothesis] = []
        seen_hypothesis_ids: set[str] = set()
        for candidate in generated:
            if candidate.record_id not in seen_hypothesis_ids and candidate.record_id not in known_hypotheses:
                unique_generated.append(candidate)
                seen_hypothesis_ids.add(candidate.record_id)
        for item in unique_generated:
            written += int(self._persist(item))
        unparsed = [item.record_id for item in unresolved if not any(h.question_id == item.record_id for h in unique_generated)]
        reports.append(StageReport(4, "hypothesis_generation", "completed_with_gaps" if unparsed else "completed",
                                   len(questions) + len(hypotheses), len(unique_generated),
                                   tuple(f"Question requires a domain-specific hypothesis method: {item}" for item in unparsed)))

        # 5. Mathematical formalization: check syntax only; expressions are never executed here.
        active_question_ids = {item.record_id for item in questions}
        active_hypothesis_ids = {item.record_id for item in hypotheses}
        hypotheses_to_check = [item for item in self.store.list(kind="hypothesis", limit=10_000)
                                if isinstance(item, Hypothesis) and
                                (item.question_id in active_question_ids or item.record_id in active_hypothesis_ids)]
        formalized = 0
        formalization_gaps: list[str] = []
        for item in hypotheses_to_check:
            if not isinstance(item, Hypothesis):
                continue
            if not item.equations:
                formalization_gaps.append(item.record_id)
                continue
            try:
                for equation in item.equations:
                    validate_expression(equation)
                if item.status == HypothesisStatus.CANDIDATE:
                    self.store.transition_hypothesis(
                        item.record_id, "formalized", expected_version=item.version,
                        reviewer="optic-discovery-pipeline",
                        rationale="All supplied mathematical expressions passed the safe expression grammar validation.",
                    )
                    formalized += 1
            except ValueError as exc:
                formalization_gaps.append(f"{item.record_id}: {exc}")
        written += formalized
        reports.append(StageReport(5, "mathematical_formalization", "completed_with_gaps" if formalization_gaps else "completed",
                                   len(hypotheses_to_check), formalized,
                                   tuple(f"No validated formal expression: {item}" for item in formalization_gaps)))

        # Re-read records after stage 5: formalization increments the persisted version.
        # Later evidence transitions must use the current version, not a stale snapshot.
        hypotheses_to_check = [
            current for item in hypotheses_to_check
            if isinstance(item, Hypothesis)
            for current in [self.store.get(item.record_id)]
            if isinstance(current, Hypothesis)
        ]

        # 6. Experimental design: store and validate concrete plans, not fabricated executions.
        for item in experiments:
            written += int(self._persist(item))
        active_hypothesis_ids = {item.record_id for item in hypotheses_to_check if isinstance(item, Hypothesis)}
        stored_experiments = [item for item in self.store.list(kind="experiment", limit=10_000)
                              if isinstance(item, Experiment) and item.hypothesis_id in active_hypothesis_ids]
        reports.append(StageReport(6, "experimental_design", "completed_with_gaps" if not stored_experiments else "completed",
                                   len(hypotheses_to_check), len(stored_experiments),
                                   ("No experiment design is recorded for the active hypotheses; this pipeline does not execute experiments.",) if not stored_experiments else ()))

        # 7. Validation/falsification: integrate actual results and preserve inconclusive outcomes.
        for item in experiment_results:
            written += int(self._persist(item))
        result_to_experiment = {item.record_id: item for item in stored_experiments}
        stored_results: dict[str, list[ExperimentResult]] = {}
        for item in self.store.list(kind="experiment_result", limit=10_000):
            if isinstance(item, ExperimentResult):
                stored_results.setdefault(item.experiment_id, []).append(item)
        active_results = [result for values in stored_results.values() for result in values
                          if result.experiment_id in result_to_experiment]
        transitioned = 0
        for hypothesis in hypotheses_to_check:
            if not isinstance(hypothesis, Hypothesis) or hypothesis.record_id not in active_hypothesis_ids:
                continue
            linked_experiments = [item for item in result_to_experiment.values() if item.hypothesis_id == hypothesis.record_id]
            linked_results = [result for exp in linked_experiments for result in stored_results.get(exp.record_id, [])]
            if not linked_results:
                continue
            positive = [result for result in linked_results if result.outcome == ResultOutcome.SUPPORTS]
            negative = [result for result in linked_results if result.outcome == ResultOutcome.CONTRADICTS]
            independent_experiments = {result_to_experiment[item.experiment_id].record_id for item in positive}
            replicates = {item.replicate_id for item in positive if item.replicate_id}
            if positive and negative:
                target = "contested"
            elif positive and len(independent_experiments) >= 2 and len(replicates) >= 2:
                target = "validated"
            elif positive:
                target = "supported"
            elif negative:
                target = "rejected"
            elif linked_results:
                target = "tested"
            else:
                target = None
            if target and target != hypothesis.status.value:
                rationale = {
                    "supported": "Recorded experiment result supports the hypothesis; this is not independent replication or universal validation.",
                    "validated": "Supporting results exist across at least two experiments with distinct replicate IDs and no recorded contradictions; this remains bounded to the recorded evidence.",
                    "contested": "Both supporting and contradicting results are recorded; neither side was discarded.",
                    "rejected": "Recorded experiment results contradict the hypothesis and no supporting result is present.",
                    "tested": "Experiment results are recorded but are inconclusive or invalid; no support or rejection is asserted.",
                }[target]
                self.store.transition_hypothesis(hypothesis.record_id, target, expected_version=hypothesis.version,
                                                 reviewer="optic-discovery-pipeline", rationale=rationale)
                transitioned += 1
        written += transitioned
        reports.append(StageReport(7, "validation_and_falsification", "completed_with_gaps" if not active_results else "completed",
                                   len(stored_experiments), len(active_results),
                                   ("No experimental results are recorded for the active hypotheses; no scientific status promotion occurred.",) if not active_results else
                                   (f"Hypothesis status transitions based on recorded results: {transitioned}.",)))

        # 8. Knowledge integration: validate and persist scientific models and relationships.
        integration = [*scientific_models, *relationships]
        for item in integration:
            written += int(self._persist(item))
        reports.append(StageReport(8, "knowledge_integration", "completed", len(integration), len(integration),
                                   ("Models and relationships remain explicitly status-labeled and provenance-linked.",)))
        status = "completed" if all(item.status == "completed" for item in reports) else "completed_with_gaps"
        return DiscoveryReport.create(question.strip(), tuple(reports), written, status)
