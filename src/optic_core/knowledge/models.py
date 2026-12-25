"""Versioned scientific knowledge records with explicit epistemic status."""
from __future__ import annotations

from dataclasses import dataclass, field, fields, is_dataclass
from datetime import datetime, timezone
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Mapping
import math
import json
import uuid


class EvidencePolarity(StrEnum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    QUALIFIES = "qualifies"


class HypothesisStatus(StrEnum):
    CANDIDATE = "candidate"
    FORMALIZED = "formalized"
    TESTED = "tested"
    SUPPORTED = "supported"
    CONTESTED = "contested"
    VALIDATED = "validated"
    REJECTED = "rejected"


class ResultOutcome(StrEnum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    INCONCLUSIVE = "inconclusive"
    INVALID = "invalid"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _freeze(value: Any, *, depth: int = 0) -> Any:
    if depth > 20:
        raise ValueError("metadata nesting exceeds 20 levels")
    if value is None or isinstance(value, (str, bool, int)):
        if isinstance(value, str) and len(value) > 100_000:
            raise ValueError("metadata string is too long")
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("metadata numbers must be finite")
        return value
    if isinstance(value, Mapping):
        if len(value) > 10_000:
            raise ValueError("metadata mapping is too large")
        result: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str) or not key or len(key) > 256:
                raise ValueError("metadata keys must be non-empty bounded strings")
            result[key] = _freeze(item, depth=depth + 1)
        return MappingProxyType(result)
    if isinstance(value, (list, tuple)):
        if len(value) > 10_000:
            raise ValueError("metadata sequence is too large")
        return tuple(_freeze(item, depth=depth + 1) for item in value)
    raise ValueError(f"metadata contains unsupported value type: {type(value).__name__}")


def json_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: json_value(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [json_value(item) for item in value]
    if isinstance(value, StrEnum):
        return value.value
    return value


def _text(name: str, value: str, *, optional: bool = False, limit: int = 100_000) -> None:
    if not isinstance(value, str) or len(value) > limit or (not optional and not value.strip()):
        raise ValueError(f"{name} must be {'optional ' if optional else ''}bounded text")


def _sequence(name: str, values: tuple[str, ...], *, limit: int = 100) -> None:
    if not isinstance(values, (tuple, list)) or len(values) > limit or any(
        not isinstance(item, str) or not item.strip() or len(item) > 4_000 for item in values
    ):
        raise ValueError(f"{name} must be a bounded sequence of non-empty strings")


def _unit_interval(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be finite and between zero and one")


@dataclass(frozen=True, slots=True, kw_only=True)
class KnowledgeRecord:
    record_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: str = field(default_factory=utc_now)
    metadata: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)
    version: int = 1

    KIND = "record"

    def __post_init__(self) -> None:
        _text("record_id", self.record_id, limit=256)
        _text("created_at", self.created_at, limit=100)
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
        frozen = _freeze(self.metadata)
        if len(json.dumps(json_value(frozen), ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")) > 64_000:
            raise ValueError("record metadata exceeds 64 KB")
        object.__setattr__(self, "metadata", frozen)


@dataclass(frozen=True, slots=True, kw_only=True)
class Source(KnowledgeRecord):
    uri: str
    title: str
    source_type: str
    publisher: str = ""
    published_at: str = ""
    accessed_at: str = field(default_factory=utc_now)
    license: str = ""
    KIND = "source"

    def __post_init__(self) -> None:
        super(Source, self).__post_init__()
        for n in ("uri", "title", "source_type"):
            _text(n, getattr(self, n), limit=4_000)
        for n in ("publisher", "published_at", "accessed_at", "license"):
            _text(n, getattr(self, n), optional=True, limit=4_000)
        from urllib.parse import urlsplit
        parsed = urlsplit(self.uri)
        try:
            _ = parsed.port
        except ValueError as exc:
            raise ValueError("source URI contains an invalid port") from exc
        if parsed.scheme not in {"https", "http"} or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("source URI must be HTTP(S) without embedded credentials")


@dataclass(frozen=True, slots=True, kw_only=True)
class Document(KnowledgeRecord):
    source_id: str
    title: str
    abstract: str = ""
    content_digest: str = ""
    document_type: str = "paper"
    full_text_location: str = ""
    KIND = "document"

    def __post_init__(self) -> None:
        super(Document, self).__post_init__()
        _text("source_id", self.source_id, limit=256)
        _text("title", self.title, limit=10_000)
        _text("abstract", self.abstract, optional=True)
        _text("content_digest", self.content_digest, optional=True, limit=128)
        if self.content_digest and (len(self.content_digest) != 64 or any(c not in "0123456789abcdef" for c in self.content_digest.lower())):
            raise ValueError("content_digest must be a SHA-256 hexadecimal digest")
        _text("document_type", self.document_type, limit=128)
        _text("full_text_location", self.full_text_location, optional=True, limit=4_000)


@dataclass(frozen=True, slots=True, kw_only=True)
class Claim(KnowledgeRecord):
    document_id: str
    text: str
    domain: str
    epistemic_status: str = "unverified"
    confidence: float = 0.0
    KIND = "claim"

    def __post_init__(self) -> None:
        super(Claim, self).__post_init__()
        _text("document_id", self.document_id, limit=256)
        _text("text", self.text)
        _text("domain", self.domain, limit=256)
        if self.epistemic_status not in {"unverified", "supported", "contested", "rejected"}:
            raise ValueError("invalid claim epistemic_status")
        _unit_interval("confidence", self.confidence)


@dataclass(frozen=True, slots=True, kw_only=True)
class Evidence(KnowledgeRecord):
    claim_id: str
    source_id: str
    polarity: EvidencePolarity
    evidence_type: str
    excerpt: str
    locator: str = ""
    strength: float = 0.0
    # Version pins are populated by ScientificKnowledgeStore when a new
    # evidence record is committed. None is retained for legacy/imported rows
    # whose historical source versions cannot be reconstructed safely.
    claim_version: int | None = None
    source_version: int | None = None
    document_id: str | None = None
    document_version: int | None = None
    KIND = "evidence"

    def __post_init__(self) -> None:
        super(Evidence, self).__post_init__()
        _text("claim_id", self.claim_id, limit=256)
        _text("source_id", self.source_id, limit=256)
        object.__setattr__(self, "polarity", EvidencePolarity(self.polarity))
        _text("evidence_type", self.evidence_type, limit=256)
        _text("excerpt", self.excerpt, optional=True)
        _text("locator", self.locator, optional=True, limit=4_000)
        _unit_interval("strength", self.strength)
        if self.document_id is not None:
            _text("document_id", self.document_id, limit=256)
        if (self.claim_version is None) != (self.source_version is None):
            raise ValueError("claim and source version pins must be supplied together")
        if self.document_version is not None and self.document_id is None:
            raise ValueError("document_version requires document_id")
        for name, value in (("claim_version", self.claim_version),
                            ("source_version", self.source_version),
                            ("document_version", self.document_version)):
            if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 1):
                raise ValueError(f"{name} must be a positive integer")


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchQuestion(KnowledgeRecord):
    question: str
    domain: str
    status: str = "open"
    KIND = "research_question"

    def __post_init__(self) -> None:
        super(ResearchQuestion, self).__post_init__()
        _text("question", self.question, limit=10_000)
        _text("domain", self.domain, limit=256)
        if self.status not in {"open", "investigating", "answered", "deferred"}:
            raise ValueError("invalid research question status")


@dataclass(frozen=True, slots=True, kw_only=True)
class Hypothesis(KnowledgeRecord):
    question_id: str
    statement: str
    rationale: str
    status: HypothesisStatus = HypothesisStatus.CANDIDATE
    equations: tuple[str, ...] = ()
    KIND = "hypothesis"

    def __post_init__(self) -> None:
        super(Hypothesis, self).__post_init__()
        _text("question_id", self.question_id, limit=256)
        _text("statement", self.statement)
        _text("rationale", self.rationale, optional=True)
        object.__setattr__(self, "status", HypothesisStatus(self.status))
        _sequence("equations", self.equations)
        object.__setattr__(self, "equations", tuple(self.equations))


@dataclass(frozen=True, slots=True, kw_only=True)
class Experiment(KnowledgeRecord):
    hypothesis_id: str
    design: str
    protocol: str
    independent_variables: tuple[str, ...]
    dependent_variables: tuple[str, ...]
    controls: tuple[str, ...] = ()
    outcome_metric: str = ""
    decision_threshold: str = ""
    preregistered_at: str = ""
    KIND = "experiment"

    def __post_init__(self) -> None:
        super(Experiment, self).__post_init__()
        _text("hypothesis_id", self.hypothesis_id, limit=256)
        _text("design", self.design)
        _text("protocol", self.protocol)
        for n in ("independent_variables", "dependent_variables", "controls"):
            _sequence(n, getattr(self, n))
            object.__setattr__(self, n, tuple(getattr(self, n)))
        if not self.dependent_variables:
            raise ValueError("at least one dependent variable is required")
        _text("outcome_metric", self.outcome_metric, optional=True, limit=4_000)
        _text("decision_threshold", self.decision_threshold, optional=True, limit=4_000)
        _text("preregistered_at", self.preregistered_at, optional=True, limit=100)


@dataclass(frozen=True, slots=True, kw_only=True)
class ExperimentResult(KnowledgeRecord):
    experiment_id: str
    outcome: ResultOutcome
    observed_result: str
    measured_value: float | None = None
    uncertainty: float | None = None
    analysis_method: str = ""
    replicate_id: str = ""
    KIND = "experiment_result"

    def __post_init__(self) -> None:
        super(ExperimentResult, self).__post_init__()
        _text("experiment_id", self.experiment_id, limit=256)
        object.__setattr__(self, "outcome", ResultOutcome(self.outcome))
        _text("observed_result", self.observed_result)
        for n in ("measured_value", "uncertainty"):
            value = getattr(self, n)
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)):
                raise ValueError(f"{n} must be a finite number or None")
        if self.uncertainty is not None and self.uncertainty < 0:
            raise ValueError("uncertainty cannot be negative")
        _text("analysis_method", self.analysis_method, optional=True, limit=4_000)
        _text("replicate_id", self.replicate_id, optional=True, limit=256)


@dataclass(frozen=True, slots=True, kw_only=True)
class ScientificModel(KnowledgeRecord):
    title: str
    domain: str
    formulation: str
    assumptions: tuple[str, ...]
    limitations: tuple[str, ...]
    evidence_ids: tuple[str, ...] = ()
    validation_status: str = "unvalidated"
    KIND = "scientific_model"

    def __post_init__(self) -> None:
        super(ScientificModel, self).__post_init__()
        for n in ("title", "domain", "formulation"):
            _text(n, getattr(self, n))
        for n in ("assumptions", "limitations"):
            _sequence(n, getattr(self, n))
            object.__setattr__(self, n, tuple(getattr(self, n)))
        _sequence("evidence_ids", self.evidence_ids)
        object.__setattr__(self, "evidence_ids", tuple(self.evidence_ids))
        if self.validation_status not in {"unvalidated", "provisional", "validated", "contested", "rejected"}:
            raise ValueError("invalid model validation_status")


@dataclass(frozen=True, slots=True, kw_only=True)
class Relationship(KnowledgeRecord):
    subject_id: str
    relation_type: str
    object_id: str
    evidence_ids: tuple[str, ...] = ()
    confidence: float = 0.0
    status: str = "candidate"
    KIND = "relationship"

    def __post_init__(self) -> None:
        super(Relationship, self).__post_init__()
        for n in ("subject_id", "relation_type", "object_id"):
            _text(n, getattr(self, n), limit=256)
        _sequence("evidence_ids", self.evidence_ids)
        object.__setattr__(self, "evidence_ids", tuple(self.evidence_ids))
        _unit_interval("confidence", self.confidence)
        if self.status not in {"candidate", "formalized", "supported", "contested", "validated", "rejected"}:
            raise ValueError("invalid relationship status")


RECORD_TYPES: dict[str, type[KnowledgeRecord]] = {
    cls.KIND: cls for cls in (Source, Document, Claim, Evidence, ResearchQuestion, Hypothesis,
                              Experiment, ExperimentResult, ScientificModel, Relationship)
}


def record_to_dict(record: KnowledgeRecord) -> dict[str, Any]:
    if not isinstance(record, KnowledgeRecord) or not is_dataclass(record):
        raise TypeError("record must be a KnowledgeRecord")
    return {f.name: json_value(getattr(record, f.name)) for f in fields(record)}


def record_from_dict(kind: str, value: dict[str, Any]) -> KnowledgeRecord:
    cls = RECORD_TYPES.get(kind)
    if cls is None:
        raise ValueError(f"unsupported knowledge record kind: {kind}")
    if not isinstance(value, dict):
        raise ValueError("knowledge record payload must be an object")
    value = dict(value)
    for key in ("equations", "independent_variables", "dependent_variables", "controls", "assumptions", "limitations", "evidence_ids"):
        if key in value and isinstance(value[key], list):
            value[key] = tuple(value[key])
    return cls(**value)
