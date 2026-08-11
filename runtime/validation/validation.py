"""Runtime invariant checks that stop execution immediately."""

from __future__ import annotations

from runtime.contracts.errors import InvariantViolation
from runtime.contracts.types import Time
from runtime.entities import EntityRegistry
from runtime.events import BaseEvent
from runtime.queues import QueueRegistry
from runtime.resources import ReservationRuntime, ResourceRegistry
from runtime.scheduler import SimulationScheduler


class ValidationRuntime:
    """Owns generic runtime invariants."""

    def __init__(self) -> None:
        self.validation_failures = 0
        self._last_clock_time: Time = 0.0
        self._last_event_order: tuple[Time, int, int] | None = None

    def reset(self, *, current_time: Time = 0.0) -> None:
        self.validation_failures = 0
        self._last_clock_time = current_time
        self._last_event_order = None

    def validate_clock_monotonic(self, next_time: Time) -> None:
        if next_time < self._last_clock_time:
            self._fail("clock monotonicity violated")
        self._last_clock_time = next_time

    def validate_event_ordering(self, event: BaseEvent) -> None:
        current = (event.scheduled_time, event.priority, event.sequence_id)
        if self._last_event_order is not None and current < self._last_event_order:
            self._fail("event ordering violated")
        self._last_event_order = current

    def validate_event_references(
        self,
        event: BaseEvent,
        entities: EntityRegistry | None = None,
        resources: ResourceRegistry | None = None,
    ) -> None:
        if event.sequence_id < 0:
            self._fail("event sequence_id is not assigned")
        if entities is not None:
            for entity_id in event.entity_refs:
                if not entities.exists(entity_id):
                    self._fail(f"event references missing entity or batch: {entity_id}")
        if resources is not None:
            for resource_id in event.resource_refs:
                if not resources.exists(resource_id):
                    self._fail(f"event references missing resource: {resource_id}")

    def validate_scheduler(self, scheduler: SimulationScheduler) -> None:
        pending = scheduler.pending_events()
        if list(pending) != sorted(pending, key=lambda e: (e.scheduled_time, e.priority, e.sequence_id)):
            self._fail("scheduler pending events are not ordered")

    def validate_queues(self, queues: QueueRegistry) -> None:
        for queue in queues.queues():
            if queue.capacity is not None and queue.size > queue.capacity:
                self._fail(f"queue capacity violated: {queue.queue_id}")

    def validate_reservations(self, reservations: ReservationRuntime) -> None:
        ids = [reservation.reservation_id for reservation in reservations.active_reservations()]
        if len(ids) != len(set(ids)):
            self._fail("duplicate active reservations")

    def validate_snapshot_time(self, snapshot_time: Time) -> None:
        if snapshot_time < 0:
            self._fail("snapshot time cannot be negative")

    def _fail(self, message: str) -> None:
        self.validation_failures += 1
        raise InvariantViolation(message)
