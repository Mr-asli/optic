"""Bounded, transient working context. Wake memory is not durable storage."""
from collections import deque
from threading import RLock

from ..contracts import MemoryRecord


class WakeMemory:
    def __init__(self, max_items: int = 64, max_chars: int = 24_000) -> None:
        if (isinstance(max_items, bool) or not isinstance(max_items, int) or max_items < 1
                or isinstance(max_chars, bool) or not isinstance(max_chars, int) or max_chars < 1):
            raise ValueError("WakeMemory limits must be positive")
        self._records: deque[MemoryRecord] = deque()
        self.max_items = max_items
        self.max_chars = max_chars
        self._char_count = 0
        self._lock = RLock()

    def add(self, record: MemoryRecord) -> None:
        if not isinstance(record, MemoryRecord):
            raise TypeError("WakeMemory accepts MemoryRecord instances only")
        if len(record.content) > self.max_chars:
            raise ValueError("record exceeds the entire WakeMemory character budget")
        with self._lock:
            self._records.append(record)
            self._char_count += len(record.content)
            while len(self._records) > self.max_items or self._char_count > self.max_chars:
                removed = self._records.popleft()
                self._char_count -= len(removed.content)

    def snapshot(self) -> tuple[MemoryRecord, ...]:
        with self._lock:
            return tuple(self._records)

    def clear(self) -> None:
        with self._lock:
            self._records.clear()
            self._char_count = 0

    def __len__(self) -> int:
        with self._lock:
            return len(self._records)
