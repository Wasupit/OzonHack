"""Runtime deadlock diagnostics for integrated execution."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

from runtime.contracts import InvariantViolation
from runtime import SimulationRuntime
from warehouse.domain import WarehouseDomain


@dataclass(frozen=True, slots=True)
class DeadlockDiagnostic:
    reason: str
    simulation_time: float
    pending_events: int
    active_reservations: int
    queue_sizes: Mapping[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "queue_sizes", MappingProxyType(dict(self.queue_sizes)))

    def to_dict(self) -> dict[str, Any]:
        return {
            "reason": self.reason,
            "simulation_time": self.simulation_time,
            "pending_events": self.pending_events,
            "active_reservations": self.active_reservations,
            "queue_sizes": dict(self.queue_sizes),
        }


class DeadlockDetector:
    """Detects no-event, reservation and queue-stall deadlocks."""

    def __init__(self) -> None:
        self.diagnostics: list[DeadlockDiagnostic] = []

    def check_before_step(self, runtime: SimulationRuntime, domain: WarehouseDomain, *, completion_reached: bool) -> None:
        if runtime.scheduler.pending_count() == 0 and not completion_reached:
            self._fail(runtime, "no executable events before warehouse completion")
        if runtime.reservations.active_reservations() and not domain.operational.has_active_operations():
            self._fail(runtime, "resources remain reserved before next event")

    def check_after_step(self, runtime: SimulationRuntime, domain: WarehouseDomain) -> None:
        if runtime.reservations.active_reservations() and not domain.operational.has_active_operations():
            self._fail(runtime, "resources remain reserved after event completion")

    def _fail(self, runtime: SimulationRuntime, reason: str) -> None:
        diagnostic = DeadlockDiagnostic(
            reason=reason,
            simulation_time=runtime.clock.current_time,
            pending_events=runtime.scheduler.pending_count(),
            active_reservations=len(runtime.reservations.active_reservations()),
            queue_sizes={queue.queue_id: queue.size for queue in runtime.queues.queues()},
        )
        self.diagnostics.append(diagnostic)
        raise InvariantViolation(f"deadlock detected: {reason}")
