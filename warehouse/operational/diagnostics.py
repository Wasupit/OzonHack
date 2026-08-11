"""Structured operational diagnostics for P6 real execution."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping


@dataclass(frozen=True, slots=True)
class OperationalDiagnosticsSnapshot:
    operation_execution_count: int
    retry_count: int
    queue_growth: Mapping[str, int] = field(default_factory=dict)
    resource_utilization: Mapping[str, float] = field(default_factory=dict)
    resource_blocking: Mapping[str, int] = field(default_factory=dict)
    resource_starvation: int = 0
    travel_utilization: float = 0.0
    buffer_occupancy: Mapping[str, int] = field(default_factory=dict)
    maximum_concurrent_resources: int = 0
    maximum_concurrent_operations: int = 0

    def __post_init__(self) -> None:
        object.__setattr__(self, "queue_growth", MappingProxyType(dict(self.queue_growth)))
        object.__setattr__(self, "resource_utilization", MappingProxyType(dict(self.resource_utilization)))
        object.__setattr__(self, "resource_blocking", MappingProxyType(dict(self.resource_blocking)))
        object.__setattr__(self, "buffer_occupancy", MappingProxyType(dict(self.buffer_occupancy)))

    def to_dict(self) -> dict[str, Any]:
        return {
            "operation_execution_count": self.operation_execution_count,
            "retry_count": self.retry_count,
            "queue_growth": dict(self.queue_growth),
            "resource_utilization": dict(self.resource_utilization),
            "resource_blocking": dict(self.resource_blocking),
            "resource_starvation": self.resource_starvation,
            "travel_utilization": self.travel_utilization,
            "buffer_occupancy": dict(self.buffer_occupancy),
            "maximum_concurrent_resources": self.maximum_concurrent_resources,
            "maximum_concurrent_operations": self.maximum_concurrent_operations,
        }


class OperationalDiagnostics:
    """Builds structured diagnostics from operational runtime and queues."""

    def __init__(self) -> None:
        self.maximum_concurrent_resources = 0
        self.maximum_concurrent_operations = 0

    def observe(self, runtime: object) -> None:
        active_resources = len(runtime.runtime.reservations.active_reservations())
        self.maximum_concurrent_resources = max(self.maximum_concurrent_resources, active_resources)
        self.maximum_concurrent_operations = max(self.maximum_concurrent_operations, runtime.active_operation_count())

    def snapshot(self, runtime: object) -> OperationalDiagnosticsSnapshot:
        now = runtime.runtime.clock.current_time
        resource_stats = runtime.statistics_snapshot()
        resource_utilization = {
            resource_id: (float(stats["busy_time"]) / now if now > 0 else 0.0)
            for resource_id, stats in resource_stats.items()
        }
        blocking: dict[str, int] = {}
        for context in runtime.contexts.values():
            if context.state.value == "blocked":
                blocking[context.operation_type] = blocking.get(context.operation_type, 0) + 1
        queues = {queue.queue_id: queue.size for queue in runtime.runtime.queues.queues()}
        travel_time = sum(context.travel_time for context in runtime.contexts.values())
        service_time = sum(context.service_time for context in runtime.contexts.values())
        return OperationalDiagnosticsSnapshot(
            operation_execution_count=runtime.runtime.metrics.counters.get("operation_count", 0),
            retry_count=runtime.runtime.metrics.counters.get("operation_retries", 0),
            queue_growth=queues,
            resource_utilization=resource_utilization,
            resource_blocking=blocking,
            resource_starvation=runtime.starvation_count,
            travel_utilization=travel_time / (travel_time + service_time) if travel_time + service_time > 0 else 0.0,
            buffer_occupancy=queues,
            maximum_concurrent_resources=self.maximum_concurrent_resources,
            maximum_concurrent_operations=self.maximum_concurrent_operations,
        )
