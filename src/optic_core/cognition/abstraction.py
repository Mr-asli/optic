"""Feature-overlap abstractions with explicit lexical/structural semantics."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping
from itertools import islice


@dataclass(frozen=True, slots=True)
class Abstraction:
    common_features: tuple[str, ...]
    member_ids: tuple[str, ...]
    method: str = "exact_feature_intersection"


def derive_abstraction(items: Mapping[str, Iterable[str]], *, min_shared_features: int = 1) -> Abstraction:
    if not isinstance(items, Mapping) or not 2 <= len(items) <= 10_000:
        raise ValueError("abstraction requires between 2 and 10000 items")
    if isinstance(min_shared_features, bool) or not isinstance(min_shared_features, int) or not 1 <= min_shared_features <= 100:
        raise ValueError("min_shared_features must be between 1 and 100")
    normalized: dict[str, set[str]] = {}
    for key, features in items.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError("item IDs must be non-empty text")
        if isinstance(features, str):
            raise ValueError("features must be a sequence of feature strings, not a single string")
        values = tuple(islice(iter(features), 1_001))
        if len(values) > 1_000 or any(not isinstance(x, str) or not x.strip() for x in values):
            raise ValueError("features must be bounded non-empty strings")
        normalized[key] = {x.casefold().strip() for x in values}
    shared = set.intersection(*normalized.values()) if normalized else set()
    if len(shared) < min_shared_features:
        raise ValueError("items do not share enough exact features for an abstraction")
    return Abstraction(tuple(sorted(shared)), tuple(sorted(normalized)))
