"""Machine-readable simulation integrity report."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping


@dataclass(frozen=True, slots=True)
class SimulationIntegrityReport:
    execution_completed: bool
    simulation_duration: float
    virtual_time: float
    events_executed: int
    entities_created: int
    batches_created: int
    entities_completed: int
    reservations_created: int
    queues_used: int
    validation_status: str
    warnings: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()
    health: Mapping[str, Any] = field(default_factory=dict)
    flow: Mapping[str, Any] = field(default_factory=dict)
    analytics: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "warnings", tuple(self.warnings))
        object.__setattr__(self, "errors", tuple(self.errors))
        object.__setattr__(self, "health", MappingProxyType(dict(self.health)))
        object.__setattr__(self, "flow", MappingProxyType(dict(self.flow)))
        object.__setattr__(self, "analytics", MappingProxyType(dict(self.analytics)))

    def to_dict(self) -> dict[str, Any]:
        return {
            "execution_completed": self.execution_completed,
            "simulation_duration": self.simulation_duration,
            "virtual_time": self.virtual_time,
            "events_executed": self.events_executed,
            "entities_created": self.entities_created,
            "batches_created": self.batches_created,
            "entities_completed": self.entities_completed,
            "reservations_created": self.reservations_created,
            "queues_used": self.queues_used,
            "validation_status": self.validation_status,
            "warnings": self.warnings,
            "errors": self.errors,
            "health": dict(self.health),
            "flow": dict(self.flow),
            "analytics": dict(self.analytics),
        }
