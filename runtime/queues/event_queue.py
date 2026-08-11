"""Deterministic priority queue for scheduled events."""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field

from runtime.contracts.errors import InvariantViolation
from runtime.events.base import BaseEvent


@dataclass(order=True, frozen=True, slots=True)
class _EventQueueItem:
    sort_key: tuple[float, int, int]
    event_id: str = field(compare=False)
    event: BaseEvent = field(compare=False)


class EventQueue:
    """Priority queue ordered by time, priority, then sequence id."""

    def __init__(self) -> None:
        self._heap: list[_EventQueueItem] = []
        self._events: dict[str, BaseEvent] = {}

    def push(self, event: BaseEvent) -> None:
        if event.sequence_id < 0:
            raise InvariantViolation("scheduled event must have a sequence_id")
        if not event.event_id:
            raise InvariantViolation("scheduled event must have an event_id")
        if event.event_id in self._events:
            raise InvariantViolation(f"duplicate event_id: {event.event_id}")
        item = _EventQueueItem(
            sort_key=(event.scheduled_time, event.priority, event.sequence_id),
            event_id=event.event_id,
            event=event,
        )
        self._events[event.event_id] = event
        heapq.heappush(self._heap, item)

    def pop(self) -> BaseEvent:
        self._discard_removed_head()
        if not self._heap:
            raise InvariantViolation("cannot pop from empty event queue")
        item = heapq.heappop(self._heap)
        del self._events[item.event_id]
        return item.event

    def peek(self) -> BaseEvent | None:
        self._discard_removed_head()
        return self._heap[0].event if self._heap else None

    def remove(self, event_id: str) -> BaseEvent:
        try:
            event = self._events.pop(event_id)
        except KeyError as exc:
            raise InvariantViolation(f"event not found: {event_id}") from exc
        return event

    def contains(self, event_id: str) -> bool:
        return event_id in self._events

    def clear(self) -> None:
        self._heap.clear()
        self._events.clear()

    def to_tuple(self) -> tuple[BaseEvent, ...]:
        return tuple(sorted(self._events.values(), key=lambda e: (e.scheduled_time, e.priority, e.sequence_id)))

    def __len__(self) -> int:
        return len(self._events)

    def _discard_removed_head(self) -> None:
        while self._heap and self._heap[0].event_id not in self._events:
            heapq.heappop(self._heap)
