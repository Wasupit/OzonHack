"""Runtime-level metrics, not logistics KPIs."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

from runtime.contracts.types import Time
from runtime.events import RuntimeSignal


@dataclass(frozen=True, slots=True)
class MetricSample:
    metric_id: str
    value: float
    simulation_time: Time
    unit: str = "count"
    tags: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "tags", MappingProxyType(dict(self.tags)))


class MetricsRuntime:
    """Owns deterministic runtime metrics."""

    RUNTIME_COUNTERS = (
        "events_scheduled",
        "events_cancelled",
        "events_executed",
        "event_failures",
        "queue_operations",
        "resource_reservations",
        "snapshot_count",
        "validation_failures",
        "replay_count",
    )

    RUNTIME_GAUGES = (
        "dispatcher_latency",
        "entity_count",
        "batch_count",
        "memory_estimate",
        "simulation_speed",
        "event_throughput",
        "pending_events",
    )

    def __init__(self) -> None:
        self.counters: dict[str, int] = {metric_id: 0 for metric_id in self.RUNTIME_COUNTERS}
        self.samples: list[MetricSample] = []

    def increment(self, metric_id: str, amount: int = 1) -> None:
        self.counters[metric_id] = self.counters.get(metric_id, 0) + amount

    def observe(
        self,
        metric_id: str,
        value: float,
        simulation_time: Time,
        *,
        unit: str = "count",
        tags: Mapping[str, Any] | None = None,
    ) -> None:
        self.samples.append(MetricSample(metric_id, value, simulation_time, unit, tags or {}))

    def handle_signal(self, signal: RuntimeSignal) -> None:
        if signal.signal_type == "event_finished":
            self.increment("events_executed")
            self.observe("events_executed", self.counters["events_executed"], signal.simulation_time)
        elif signal.signal_type == "event_failed":
            self.increment("event_failures")

    def snapshot(self) -> dict[str, object]:
        return {"counters": dict(self.counters), "samples": tuple(self.samples)}

    def restore(self, snapshot: dict[str, object]) -> None:
        self.counters = dict(snapshot["counters"])
        self.samples = list(snapshot["samples"])
