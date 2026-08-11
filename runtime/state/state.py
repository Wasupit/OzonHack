"""Single source of truth for runtime-owned state."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

from runtime.clock import SimulationClock
from runtime.entities import EntityRegistry
from runtime.metrics import MetricsRuntime
from runtime.queues import QueueRegistry
from runtime.resources import ResourceRegistry
from runtime.scenario import ScenarioRuntime
from runtime.scheduler import SimulationScheduler


@dataclass(slots=True)
class RuntimeStatistics:
    events_executed: int = 0
    events_scheduled: int = 0
    events_cancelled: int = 0
    snapshots_created: int = 0
    validation_failures: int = 0
    replays_executed: int = 0


@dataclass(slots=True)
class SimulationState:
    clock: SimulationClock
    scheduler: SimulationScheduler
    entities: EntityRegistry
    resources: ResourceRegistry
    queues: QueueRegistry
    metrics: MetricsRuntime
    scenario: ScenarioRuntime
    statistics: RuntimeStatistics = field(default_factory=RuntimeStatistics)
    runtime_metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.runtime_metadata = MappingProxyType(dict(self.runtime_metadata))
