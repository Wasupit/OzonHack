"""CLI/debug helpers for current integrated runtime state."""

from __future__ import annotations

from typing import Any

from runtime import SimulationRuntime
from warehouse.domain import WarehouseDomain


class DebugRuntime:
    """Read-only current state inspection utilities."""

    def __init__(self, runtime: SimulationRuntime, domain: WarehouseDomain) -> None:
        self.runtime = runtime
        self.domain = domain

    def current_entities(self) -> dict[str, str]:
        return {entity.entity_id: entity.state for entity in self.runtime.entities.entities()}

    def current_batches(self) -> dict[str, tuple[str, int]]:
        return {batch.batch_id: (batch.state, batch.quantity) for batch in self.runtime.entities.batches()}

    def current_queues(self) -> dict[str, int]:
        return {queue.queue_id: queue.size for queue in self.runtime.queues.queues()}

    def current_resources(self) -> dict[str, tuple[str, int]]:
        return {
            resource.resource_id: (resource.state.value, resource.occupied_capacity)
            for resource in self.runtime.resources.resources()
        }

    def pending_events(self) -> tuple[dict[str, Any], ...]:
        return tuple(
            {
                "simulation_time": event.scheduled_time,
                "event_id": event.event_id,
                "event_type": event.event_type,
                "sequence_id": event.sequence_id,
            }
            for event in self.runtime.scheduler.pending_events()
        )

    def active_reservations(self) -> tuple[str, ...]:
        return tuple(reservation.reservation_id for reservation in self.runtime.reservations.active_reservations())

    def current_clock(self) -> dict[str, Any]:
        return {
            "current_time": self.runtime.clock.current_time,
            "event_counter": self.runtime.clock.event_counter,
            "is_running": self.runtime.clock.is_running,
            "is_paused": self.runtime.clock.is_paused,
        }

    def current_metrics(self) -> dict[str, Any]:
        return self.runtime.metrics.snapshot()
