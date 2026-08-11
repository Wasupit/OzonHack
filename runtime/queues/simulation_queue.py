"""Reusable queues for entities, batches and future domain payloads."""

from __future__ import annotations

import heapq
from collections import deque
from dataclasses import dataclass
from enum import StrEnum
from typing import Generic, TypeVar

from runtime.contracts.errors import InvariantViolation
from runtime.contracts.types import Time

T = TypeVar("T")


class QueuePolicy(StrEnum):
    FIFO = "fifo"
    PRIORITY = "priority"
    BATCH = "batch"


@dataclass(frozen=True, slots=True)
class QueueEntry(Generic[T]):
    item_id: str
    item: T
    priority: int
    sequence_id: int
    enqueued_time: Time


@dataclass(slots=True)
class QueueStatistics:
    enqueued_count: int = 0
    dequeued_count: int = 0
    overflow_count: int = 0
    max_size: int = 0
    total_wait_time: float = 0.0


class SimulationQueue(Generic[T]):
    """Capacity-aware queue supporting FIFO, priority and batch payloads."""

    def __init__(self, queue_id: str, *, policy: QueuePolicy = QueuePolicy.FIFO, capacity: int | None = None) -> None:
        if not queue_id:
            raise ValueError("queue_id is required")
        if capacity is not None and capacity < 0:
            raise ValueError("queue capacity cannot be negative")
        self.queue_id = queue_id
        self.policy = policy
        self.capacity = capacity
        self.statistics = QueueStatistics()
        self._next_sequence_id = 0
        self._items: dict[str, QueueEntry[T]] = {}
        self._fifo: deque[str] = deque()
        self._priority_heap: list[tuple[int, int, str]] = []

    def enqueue(self, item_id: str, item: T, *, priority: int = 0, current_time: Time = 0.0) -> QueueEntry[T]:
        if item_id in self._items:
            raise InvariantViolation(f"duplicate queue item: {item_id}")
        if self.capacity is not None and len(self._items) >= self.capacity:
            self.statistics.overflow_count += 1
            raise InvariantViolation(f"queue capacity exceeded: {self.queue_id}")
        entry = QueueEntry(
            item_id=item_id,
            item=item,
            priority=priority,
            sequence_id=self._next_sequence_id,
            enqueued_time=current_time,
        )
        self._next_sequence_id += 1
        self._items[item_id] = entry
        if self.policy == QueuePolicy.PRIORITY:
            heapq.heappush(self._priority_heap, (priority, entry.sequence_id, item_id))
        else:
            self._fifo.append(item_id)
        self.statistics.enqueued_count += 1
        self.statistics.max_size = max(self.statistics.max_size, self.size)
        return entry

    def dequeue(self, *, current_time: Time = 0.0) -> QueueEntry[T]:
        if not self._items:
            raise InvariantViolation(f"cannot dequeue from empty queue: {self.queue_id}")
        item_id = self._pop_next_item_id()
        entry = self._items.pop(item_id)
        self.statistics.dequeued_count += 1
        self.statistics.total_wait_time += max(0.0, current_time - entry.enqueued_time)
        return entry

    def peek(self) -> QueueEntry[T] | None:
        if not self._items:
            return None
        if self.policy == QueuePolicy.PRIORITY:
            self._discard_removed_priority_head()
            return self._items[self._priority_heap[0][2]]
        self._discard_removed_fifo_head()
        return self._items[self._fifo[0]]

    def remove(self, item_id: str) -> QueueEntry[T]:
        try:
            return self._items.pop(item_id)
        except KeyError as exc:
            raise InvariantViolation(f"queue item not found: {item_id}") from exc

    def entries(self) -> tuple[QueueEntry[T], ...]:
        return tuple(sorted(self._items.values(), key=lambda entry: entry.sequence_id))

    def restore_entry(self, entry: QueueEntry[T]) -> None:
        if entry.item_id in self._items:
            raise InvariantViolation(f"duplicate queue item: {entry.item_id}")
        if self.capacity is not None and len(self._items) >= self.capacity:
            raise InvariantViolation(f"queue capacity exceeded during restore: {self.queue_id}")
        self._items[entry.item_id] = entry
        if self.policy == QueuePolicy.PRIORITY:
            heapq.heappush(self._priority_heap, (entry.priority, entry.sequence_id, entry.item_id))
        else:
            self._fifo.append(entry.item_id)
        self._next_sequence_id = max(self._next_sequence_id, entry.sequence_id + 1)
        self.statistics.max_size = max(self.statistics.max_size, self.size)

    def contains(self, item_id: str) -> bool:
        return item_id in self._items

    @property
    def size(self) -> int:
        return len(self._items)

    def clear(self) -> None:
        self._items.clear()
        self._fifo.clear()
        self._priority_heap.clear()

    def _pop_next_item_id(self) -> str:
        if self.policy == QueuePolicy.PRIORITY:
            self._discard_removed_priority_head()
            return heapq.heappop(self._priority_heap)[2]
        self._discard_removed_fifo_head()
        return self._fifo.popleft()

    def _discard_removed_fifo_head(self) -> None:
        while self._fifo and self._fifo[0] not in self._items:
            self._fifo.popleft()

    def _discard_removed_priority_head(self) -> None:
        while self._priority_heap and self._priority_heap[0][2] not in self._items:
            heapq.heappop(self._priority_heap)
