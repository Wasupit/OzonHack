"""Future event scheduler that owns EventQueue access."""

from __future__ import annotations

from runtime.contracts.errors import InvariantViolation
from runtime.contracts.types import Time
from runtime.events.base import BaseEvent
from runtime.queues.event_queue import EventQueue


class SimulationScheduler:
    """Owns future execution and deterministic event sequencing."""

    def __init__(self, event_queue: EventQueue | None = None) -> None:
        self._event_queue = event_queue or EventQueue()
        self._next_sequence_id = 0
        self.events_scheduled = 0
        self.events_cancelled = 0

    def schedule(self, event: BaseEvent, *, current_time: Time = 0.0) -> BaseEvent:
        if event.scheduled_time < current_time:
            raise InvariantViolation(
                f"cannot schedule event in the past: {event.scheduled_time} < {current_time}"
            )
        sequence_id = self._allocate_sequence_id(event.sequence_id)
        event_id = event.event_id or f"event-{sequence_id:012d}"
        scheduled = event.with_runtime_fields(
            event_id=event_id,
            sequence_id=sequence_id,
            creation_time=current_time,
        )
        self._event_queue.push(scheduled)
        self.events_scheduled += 1
        return scheduled

    def cancel(self, event_id: str) -> BaseEvent:
        event = self._event_queue.remove(event_id)
        self.events_cancelled += 1
        return event

    def reschedule(self, event_id: str, new_time: Time, *, current_time: Time = 0.0) -> BaseEvent:
        event = self.cancel(event_id)
        updated = BaseEvent(
            event_id="",
            event_type=event.event_type,
            scheduled_time=new_time,
            priority=event.priority,
            source=event.source,
            parent_event=event.parent_event,
            entity_refs=event.entity_refs,
            resource_refs=event.resource_refs,
            payload=event.payload,
            metadata=event.metadata,
        )
        return self.schedule(updated, current_time=current_time)

    def peek_next(self) -> BaseEvent | None:
        return self._event_queue.peek()

    def remove(self, event_id: str) -> BaseEvent:
        return self.cancel(event_id)

    def advance(self) -> BaseEvent:
        return self._event_queue.pop()

    def clear(self) -> None:
        self._event_queue.clear()

    def reset(self) -> None:
        self._event_queue.clear()
        self._next_sequence_id = 0
        self.events_scheduled = 0
        self.events_cancelled = 0

    def pending_count(self) -> int:
        return len(self._event_queue)

    def pending_events(self) -> tuple[BaseEvent, ...]:
        return self._event_queue.to_tuple()

    @property
    def next_sequence_id(self) -> int:
        return self._next_sequence_id

    def _allocate_sequence_id(self, requested_sequence_id: int) -> int:
        if requested_sequence_id >= 0:
            if requested_sequence_id < self._next_sequence_id:
                raise InvariantViolation("requested sequence_id would break deterministic ordering")
            self._next_sequence_id = requested_sequence_id + 1
            return requested_sequence_id
        sequence_id = self._next_sequence_id
        self._next_sequence_id += 1
        return sequence_id
