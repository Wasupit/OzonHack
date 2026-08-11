"""Deterministic execution trace entries."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping


def _freeze(value: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return MappingProxyType(dict(value or {}))


@dataclass(frozen=True, slots=True)
class SimulationTraceEntry:
    """Single event trace record used by timeline, replay and diagnostics."""

    simulation_time: float
    sequence_id: int
    event_id: str
    event_type: str
    entity_id: str | None
    entity_type: str | None
    resource_id: str | None
    queue: str | None
    previous_state: Mapping[str, Any] = field(default_factory=dict)
    new_state: Mapping[str, Any] = field(default_factory=dict)
    duration: float = 0.0
    result: str = "ok"

    def __post_init__(self) -> None:
        object.__setattr__(self, "previous_state", _freeze(self.previous_state))
        object.__setattr__(self, "new_state", _freeze(self.new_state))

    def signature(self) -> tuple[object, ...]:
        """Stable replay comparison signature."""

        return (
            self.simulation_time,
            self.sequence_id,
            self.event_id,
            self.event_type,
            self.entity_id,
            self.entity_type,
            self.resource_id,
            self.queue,
            tuple(sorted(self.previous_state.items())),
            tuple(sorted(self.new_state.items())),
            self.result,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "simulation_time": self.simulation_time,
            "sequence_id": self.sequence_id,
            "event_id": self.event_id,
            "event_type": self.event_type,
            "entity_id": self.entity_id,
            "entity_type": self.entity_type,
            "resource_id": self.resource_id,
            "queue": self.queue,
            "previous_state": dict(self.previous_state),
            "new_state": dict(self.new_state),
            "duration": self.duration,
            "result": self.result,
        }
