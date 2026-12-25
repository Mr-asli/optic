"""Bounded lexical and optional semantic retrieval with transparent score components."""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Protocol, Sequence

from ..contracts import MemoryRecord

_TOKEN = re.compile(r"[\w'-]{2,}", re.UNICODE)


class Embedder(Protocol):
    """Optional embedding backend. Implementations must be deterministic for a model/version."""
    def embed(self, texts: Sequence[str]) -> Sequence[Sequence[float]]: ...


@dataclass(frozen=True, slots=True)
class MemoryMatch:
    record: MemoryRecord
    score: float
    matched_terms: tuple[str, ...]
    lexical_score: float = 0.0
    semantic_score: float | None = None


class LexicalMemoryIndex:
    def __init__(self, records: Sequence[MemoryRecord], *, max_records: int = 10_000) -> None:
        if isinstance(max_records, bool) or not isinstance(max_records, int) or not 1 <= max_records <= 100_000:
            raise ValueError("max_records must be between 1 and 100000")
        if (not isinstance(records, Sequence) or isinstance(records, (str, bytes))
                or len(records) > max_records or not all(isinstance(r, MemoryRecord) for r in records)):
            raise ValueError("memory index input is invalid or exceeds record limit")
        ids = [r.record_id for r in records]
        if len(ids) != len(set(ids)):
            raise ValueError("memory index record IDs must be unique")
        self._records = tuple(records)
        self._terms = tuple(Counter(_TOKEN.findall((r.content + " " + " ".join(r.tags)).casefold())) for r in records)
        self._df: Counter[str] = Counter()
        for terms in self._terms:
            self._df.update(terms.keys())

    def search(self, query: str, *, limit: int = 5, min_score: float = 0.0) -> list[MemoryMatch]:
        if not isinstance(query, str) or not query.strip() or len(query) > 10_000:
            raise ValueError("query must be non-empty text of at most 10000 characters")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100")
        if isinstance(min_score, bool) or not isinstance(min_score, (int, float)):
            raise ValueError("min_score must be finite and non-negative")
        try:
            min_score = float(min_score)
        except (OverflowError, TypeError, ValueError) as exc:
            raise ValueError("min_score must be finite and non-negative") from exc
        if not math.isfinite(min_score) or min_score < 0:
            raise ValueError("min_score must be finite and non-negative")
        terms = set(_TOKEN.findall(query.casefold()))
        if not terms:
            return []
        n = max(1, len(self._records))
        results = []
        for record, frequencies in zip(self._records, self._terms):
            matched = tuple(sorted(terms.intersection(frequencies)))
            if not matched:
                continue
            score = sum((1 + math.log(frequencies[t])) * (math.log(1 + (n / (1 + self._df[t]))) + 1) for t in matched)
            if score >= min_score:
                results.append(MemoryMatch(record, score, matched, score, None))
        results.sort(key=lambda item: (-item.score, item.record.record_id))
        return results[:limit]


class HybridMemoryRetriever:
    """Combines lexical ranking with an injected embedder; never downloads models implicitly."""
    def __init__(self, records: Sequence[MemoryRecord], embedder: Embedder | None = None, *,
                 max_records: int = 10_000, lexical_weight: float = 0.45,
                 max_embedding_chars: int = 20_000_000, max_embedding_dimensions: int = 16_384) -> None:
        if isinstance(lexical_weight, bool) or not isinstance(lexical_weight, (int, float)):
            raise ValueError("lexical_weight must be between zero and one")
        try:
            lexical_weight = float(lexical_weight)
        except (OverflowError, TypeError, ValueError) as exc:
            raise ValueError("lexical_weight must be between zero and one") from exc
        if not math.isfinite(lexical_weight) or not 0 <= lexical_weight <= 1:
            raise ValueError("lexical_weight must be between zero and one")
        for name, value, upper in (("max_records", max_records, 100_000),
                                   ("max_embedding_chars", max_embedding_chars, 100_000_000),
                                   ("max_embedding_dimensions", max_embedding_dimensions, 65_536)):
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= upper:
                raise ValueError(f"{name} is outside its valid range")
        if not isinstance(records, Sequence) or isinstance(records, (str, bytes)):
            raise ValueError("records must be a bounded sequence")
        if len(records) > max_records:
            raise ValueError("memory index input exceeds record limit")
        self.records = tuple(records)
        if any(not isinstance(record, MemoryRecord) for record in self.records):
            raise ValueError("memory index contains an invalid record")
        if sum(len(record.content) for record in self.records) > max_embedding_chars:
            raise ValueError("memory content exceeds the embedding input budget")
        self.max_embedding_dimensions = max_embedding_dimensions
        self.lexical = LexicalMemoryIndex(list(self.records), max_records=max_records)
        if embedder is not None and not callable(getattr(embedder, "embed", None)):
            raise ValueError("embedder must implement embed(texts)")
        self.embedder = embedder
        self.lexical_weight = float(lexical_weight)

    @staticmethod
    def _cosine(left: Sequence[float], right: Sequence[float]) -> float:
        if (not isinstance(left, Sequence) or isinstance(left, (str, bytes))
                or not isinstance(right, Sequence) or isinstance(right, (str, bytes))
                or len(left) != len(right) or not left):
            raise ValueError("embedding dimensions must be equal and non-empty")
        def checked(values: Sequence[float]) -> tuple[float, ...]:
            output: list[float] = []
            for value in values:
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ValueError("embeddings must contain finite numeric values")
                try:
                    converted = float(value)
                except (OverflowError, TypeError, ValueError) as exc:
                    raise ValueError("embeddings must contain finite numeric values") from exc
                if not math.isfinite(converted):
                    raise ValueError("embeddings must contain finite numeric values")
                output.append(converted)
            return tuple(output)

        left_values, right_values = checked(left), checked(right)
        # Scale each vector before norm/dot calculations. Squaring a finite but
        # very large component directly can overflow; scaling keeps intermediates
        # in [-1, 1] without changing cosine similarity.
        left_scale = max(abs(value) for value in left_values)
        right_scale = max(abs(value) for value in right_values)
        if left_scale == 0.0 or right_scale == 0.0:
            return 0.0
        left_scaled = tuple(value / left_scale for value in left_values)
        right_scaled = tuple(value / right_scale for value in right_values)
        dot = math.fsum(a * b for a, b in zip(left_scaled, right_scaled))
        norm_l = math.sqrt(math.fsum(value * value for value in left_scaled))
        norm_r = math.sqrt(math.fsum(value * value for value in right_scaled))
        similarity = dot / (norm_l * norm_r)
        # Floating-point rounding can overshoot the mathematical range slightly.
        return max(-1.0, min(1.0, similarity))

    def search(self, query: str, *, limit: int = 5) -> list[MemoryMatch]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100")
        lexical = self.lexical.search(query, limit=100)
        if self.embedder is None or not self.records:
            return [MemoryMatch(x.record, x.score, x.matched_terms, x.lexical_score, None) for x in lexical[:limit]]
        vectors = self.embedder.embed([query, *(r.content for r in self.records)])
        if not isinstance(vectors, Sequence) or isinstance(vectors, (str, bytes)) or len(vectors) != len(self.records) + 1:
            raise ValueError("embedder returned an invalid vector batch")
        if any(not isinstance(vector, Sequence) or isinstance(vector, (str, bytes)) for vector in vectors):
            raise ValueError("embedder returned a non-sequence vector")
        dimensions = len(vectors[0])
        if not 1 <= dimensions <= self.max_embedding_dimensions:
            raise ValueError("embedding dimensions are empty or exceed the configured limit")
        if any(len(vector) != dimensions for vector in vectors):
            raise ValueError("embedder returned inconsistent vector dimensions")
        semantic = {
            record.record_id: max(0.0, self._cosine(vectors[0], vector))
            for record, vector in zip(self.records, vectors[1:])
        }
        lexical_max = max((match.score for match in lexical), default=0.0)
        lexical_norm = {match.record.record_id: (match.score / lexical_max if lexical_max else 0.0)
                        for match in lexical}
        matched_terms = {match.record.record_id: match.matched_terms for match in lexical}
        results = []
        for record in self.records:
            lex = lexical_norm.get(record.record_id, 0.0)
            sem = semantic[record.record_id]
            score = self.lexical_weight * lex + (1 - self.lexical_weight) * sem
            results.append(MemoryMatch(record, score, matched_terms.get(record.record_id, ()), lex, sem))
        results.sort(key=lambda item: (-item.score, item.record.record_id))
        return results[:limit]
