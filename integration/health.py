"""Runtime health monitoring for integration diagnostics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from runtime import SimulationRuntime
from warehouse.domain import WarehouseDomain


@dataclass(frozen=True, slots=True)
class HealthSample:
    simulation_time: float
    events_executed: int
    pending_events: int
    active_reservations: int
    active_operations: int
    entity_count: int
    batch_count: int
    peak_queue_size: int
    validation_failures: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "simulation_time": self.simulation_time,
            "events_executed": self.events_executed,
            "pending_events": self.pending_events,
            "active_reservations": self.active_reservations,
            "active_operations": self.active_operations,
            "entity_count": self.entity_count,
            "batch_count": self.batch_count,
            "peak_queue_size": self.peak_queue_size,
            "validation_failures": self.validation_failures,
        }


class SimulationHealthMonitor:
    """Collects runtime-only health diagnostics."""

    def __init__(self) -> None:
        self.samples: list[HealthSample] = []
        self.peak_queue_size = 0
        self.peak_entity_count = 0
        self.peak_batch_count = 0
        self.peak_reservations = 0
        self.peak_pending_events = 0

    def sample(self, runtime: SimulationRuntime, domain: WarehouseDomain) -> HealthSample:
        queue_peak = max((queue.size for queue in runtime.queues.queues()), default=0)
        active_reservations = len(runtime.reservations.active_reservations())
        active_operations = domain.operational.active_operation_count()
        entity_count = runtime.entities.entity_count()
        batch_count = runtime.entities.batch_count()
        pending_events = runtime.scheduler.pending_count()
        self.peak_queue_size = max(self.peak_queue_size, queue_peak)
        self.peak_entity_count = max(self.peak_entity_count, entity_count)
        self.peak_batch_count = max(self.peak_batch_count, batch_count)
        self.peak_reservations = max(self.peak_reservations, active_reservations)
        self.peak_pending_events = max(self.peak_pending_events, pending_events)
        sample = HealthSample(
            simulation_time=runtime.clock.current_time,
            events_executed=runtime.clock.event_counter,
            pending_events=pending_events,
            active_reservations=active_reservations,
            active_operations=active_operations,
            entity_count=entity_count,
            batch_count=batch_count,
            peak_queue_size=self.peak_queue_size,
            validation_failures=runtime.validation.validation_failures,
        )
        self.samples.append(sample)
        return sample

    def summary(self) -> dict[str, Any]:
        return {
            "sample_count": len(self.samples),
            "peak_queue_size": self.peak_queue_size,
            "peak_entity_count": self.peak_entity_count,
            "peak_batch_count": self.peak_batch_count,
            "peak_reservations": self.peak_reservations,
            "peak_pending_events": self.peak_pending_events,
            "last_sample": self.samples[-1].to_dict() if self.samples else None,
        }

    def reset(self) -> None:
        self.samples.clear()
        self.peak_queue_size = 0
        self.peak_entity_count = 0
        self.peak_batch_count = 0
        self.peak_reservations = 0
        self.peak_pending_events = 0
