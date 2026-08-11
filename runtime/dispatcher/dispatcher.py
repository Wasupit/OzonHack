"""Generic deterministic event dispatcher."""

from __future__ import annotations

from dataclasses import dataclass, field

from runtime.clock import SimulationClock
from runtime.entities import EntityRegistry
from runtime.events import BaseEvent, EventRegistry, RuntimeEventBus, RuntimeSignal
from runtime.resources import Reservation, ReservationRuntime, ResourceRegistry
from runtime.scheduler import SimulationScheduler
from runtime.validation import ValidationRuntime


@dataclass(frozen=True, slots=True)
class EventExecutionResult:
    """Handler result consumed by the dispatcher."""

    child_events: tuple[BaseEvent, ...] = field(default_factory=tuple)


class EventDispatcher:
    """Owns generic event execution and resource reservation lifecycle."""

    def __init__(
        self,
        *,
        clock: SimulationClock,
        scheduler: SimulationScheduler,
        event_registry: EventRegistry,
        event_bus: RuntimeEventBus,
        reservation_runtime: ReservationRuntime | None = None,
        validation_runtime: ValidationRuntime | None = None,
        entity_registry: EntityRegistry | None = None,
        resource_registry: ResourceRegistry | None = None,
    ) -> None:
        self.clock = clock
        self.scheduler = scheduler
        self.event_registry = event_registry
        self.event_bus = event_bus
        self.reservation_runtime = reservation_runtime
        self.validation_runtime = validation_runtime
        self.entity_registry = entity_registry
        self.resource_registry = resource_registry

    def execute_next(self, runtime: object) -> BaseEvent | None:
        next_event = self.scheduler.peek_next()
        if not self.clock.can_execute_next(next_event.scheduled_time if next_event else None):
            return None
        event = self.scheduler.advance()
        if self.validation_runtime is not None:
            self.validation_runtime.validate_clock_monotonic(event.scheduled_time)
            self.validation_runtime.validate_event_ordering(event)
        self.clock.advance_to(event.scheduled_time)
        self.dispatch(event, runtime)
        self.clock.record_event_executed()
        return event

    def dispatch(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        self.event_bus.publish(
            RuntimeSignal(
                "event_started",
                self.clock.current_time,
                {"event_id": event.event_id, "event_type": event.event_type},
            )
        )
        if self.validation_runtime is not None:
            self.validation_runtime.validate_event_references(event, self.entity_registry, self.resource_registry)
        reservations = self._reserve_resources(event)
        try:
            handler = self.event_registry.get(event.event_type)
            raw_result = handler(event, runtime)
            result = self._normalize_result(raw_result)
            for child in result.child_events:
                schedule_event = getattr(runtime, "schedule_event", None)
                if callable(schedule_event):
                    schedule_event(child)
                else:
                    self.scheduler.schedule(child, current_time=self.clock.current_time)
            self.event_bus.publish(
                RuntimeSignal(
                    "event_finished",
                    self.clock.current_time,
                    {
                        "event_id": event.event_id,
                        "event_type": event.event_type,
                        "child_event_count": len(result.child_events),
                    },
                )
            )
            return result
        except Exception as exc:
            self.event_bus.publish(
                RuntimeSignal(
                    "event_failed",
                    self.clock.current_time,
                    {"event_id": event.event_id, "event_type": event.event_type, "error": exc.__class__.__name__},
                )
            )
            raise
        finally:
            self._release_resources(reservations)

    def _reserve_resources(self, event: BaseEvent) -> tuple[Reservation, ...]:
        if self.reservation_runtime is None:
            return ()
        reservations: list[Reservation] = []
        for resource_id in event.resource_refs:
            reservation = self.reservation_runtime.request(
                resource_id,
                owner_event_id=event.event_id,
                entity_refs=event.entity_refs,
                current_time=self.clock.current_time,
            )
            reservations.append(self.reservation_runtime.start(reservation.reservation_id))
        return tuple(reservations)

    def _release_resources(self, reservations: tuple[Reservation, ...]) -> None:
        if self.reservation_runtime is None:
            return
        for reservation in reservations:
            self.reservation_runtime.release(reservation.reservation_id)

    def _normalize_result(self, raw_result: object) -> EventExecutionResult:
        if raw_result is None:
            return EventExecutionResult()
        if isinstance(raw_result, EventExecutionResult):
            return raw_result
        raise TypeError("event handlers must return EventExecutionResult or None")
