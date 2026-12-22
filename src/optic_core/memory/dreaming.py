"""Bounded association proposals; outputs are never promoted automatically."""
from __future__ import annotations

import hashlib
from itertools import combinations
from ..contracts import DreamProposal, MemoryRecord

class DreamingEngine:
    def __init__(self, max_proposals: int = 20, max_records: int = 256) -> None:
        if isinstance(max_proposals, bool) or not isinstance(max_proposals, int) or max_proposals < 1:
            raise ValueError("max_proposals must be positive")
        if isinstance(max_records, bool) or not isinstance(max_records, int) or max_records < 2:
            raise ValueError("max_records must be at least 2")
        self.max_proposals = max_proposals
        self.max_records = max_records

    def propose(self, records: tuple[MemoryRecord, ...] | list[MemoryRecord]) -> list[DreamProposal]:
        """Suggest records sharing explicit tags; this is heuristic, not learned insight."""
        if not isinstance(records, (tuple, list)):
            raise ValueError("dreaming input must be a list or tuple of memory records")
        if len(records) > self.max_records:
            raise ValueError("dreaming input exceeds the configured record limit")
        if not all(isinstance(record, MemoryRecord) for record in records):
            raise ValueError("dreaming input accepts MemoryRecord instances only")
        record_ids = [record.record_id for record in records]
        if len(record_ids) != len(set(record_ids)):
            raise ValueError("dreaming input contains duplicate record IDs")
        proposals: list[DreamProposal] = []
        for left, right in combinations(records, 2):
            shared = sorted(set(tag.casefold() for tag in left.tags) & set(tag.casefold() for tag in right.tags))
            if not shared:
                continue
            ids = tuple(sorted((left.record_id, right.record_id)))
            digest = hashlib.sha256("|".join(ids + tuple(shared)).encode()).hexdigest()[:16]
            proposals.append(DreamProposal(
                proposal_id=f"dream-{digest}", source_record_ids=ids,
                hypothesis=f"These records may be related through: {', '.join(shared)}.",
                rationale="Deterministic tag overlap only; human review and evidence are required.",
            ))
            if len(proposals) >= self.max_proposals:
                break
        return proposals
