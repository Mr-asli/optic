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
    def __init__(self, records: list[MemoryRecord] | tuple[MemoryRecord, ...], *, max_records: int = 10_000) -> None:
        if isinstance(max_records, bool) or not isinstance(max_records, int) or max_records < 1:
            raise ValueError("max_records must be positive")
        if len(records) > max_records or not all(isinstance(r, MemoryRecord) for r in records):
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
        if isinstance(min_score, bool) or not isinstance(min_score, (int, float)) or not math.isfinite(min_score) or min_score < 0:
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
        if isinstance(lexical_weight, bool) or not isinstance(lexical_weight, (int, float)) or not math.isfinite(lexical_weight) or not 0 <= lexical_weight <= 1:
            raise ValueError("lexical_weight must be between zero and one")
        for name, value, upper in (("max_embedding_chars", max_embedding_chars, 100_000_000),
                                   ("max_embedding_dimensions", max_embedding_dimensions, 65_536)):
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= upper:
                raise ValueError(f"{name} is outside its valid range")
        self.records = tuple(records)
        if sum(len(record.content) for record in self.records) > max_embedding_chars:
            raise ValueError("memory content exceeds the embedding input budget")
        self.max_embedding_dimensions = max_embedding_dimensions
        self.lexical = LexicalMemoryIndex(list(records), max_records=max_records)
        self.embedder = embedder
        self.lexical_weight = float(lexical_weight)

    @staticmethod
    def _cosine(left: Sequence[float], right: Sequence[float]) -> float:
        if len(left) != len(right) or not left:
            raise ValueError("embedding dimensions must be equal and non-empty")
        if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in (*left, *right)):
            raise ValueError("embeddings must contain finite numeric values")
        dot = sum(a * b for a, b in zip(left, right))
        norm_l = math.sqrt(sum(a * a for a in left))
        norm_r = math.sqrt(sum(b * b for b in right))
        return 0.0 if norm_l == 0 or norm_r == 0 else dot / (norm_l * norm_r)

    def search(self, query: str, *, limit: int = 5) -> list[MemoryMatch]:
        lexical = self.lexical.search(query, limit=100)
        if self.embedder is None or not self.records:
            return [MemoryMatch(x.record, x.score, x.matched_terms, x.lexical_score, None) for x in lexical[:limit]]
        vectors = self.embedder.embed([query, *(r.content for r in self.records)])
        if not isinstance(vectors, Sequence) or len(vectors) != len(self.records) + 1:
            raise ValueError("embedder returned an invalid vector batch")
        query_vector = vectors[0]
        if len(query_vector) > self.max_embedding_dimensions:
            raise ValueError("embedding dimensions exceed configured limit")
        semantic = {r.record_id: max(0.0, self._cosine(query_vector, vector)) for r, vector in zip(self.records, vectors[1:])}
        lexical_max = max((m.score for m in lexical), default=0.0)
        lexical_norm = {m.record.record_id: (m.score / lexical_max if lexical_max else 0.0) for m in lexical}
        results = []
        for record in self.records:
            lex = lexical_norm.get(record.record_id, 0.0)
            sem = semantic[record.record_id]
            score = self.lexical_weight * lex + (1 - self.lexical_weight) * sem
            matched = next((m.matched_terms for m in lexical if m.record.record_id == record.record_id), ())
            results.append(MemoryMatch(record, score, matched, lex, sem))
        results.sort(key=lambda item: (-item.score, item.record.record_id))
        return results[:limit]
