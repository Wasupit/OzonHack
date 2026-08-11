"""Warm-up control for operational simulation runs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from runtime import SimulationRuntime
from warehouse.configuration import WarehouseConfiguration


@dataclass(frozen=True, slots=True)
class WarmupSnapshot:
    enabled: bool
    completed: bool
    completed_time: float | None
    completed_event_counter: int | None
    metric_counter_baseline: dict[str, int]
    metric_sample_baseline: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "completed": self.completed,
            "completed_time": self.completed_time,
            "completed_event_counter": self.completed_event_counter,
            "metric_counter_baseline": dict(self.metric_counter_baseline),
            "metric_sample_baseline": self.metric_sample_baseline,
        }


class WarmupRuntime:
    """Tracks warm-up by virtual time or event count without hiding timeline."""

    def __init__(self, configuration: WarehouseConfiguration) -> None:
        self.enabled = configuration.warmup_enabled
        self.duration_hours = configuration.warmup_duration_hours
        self.event_count = configuration.warmup_event_count
        self.completed = not self.enabled
        self.completed_time: float | None = None
        self.completed_event_counter: int | None = None
        self.metric_counter_baseline: dict[str, int] = {}
        self.metric_sample_baseline = 0

    def observe(self, runtime: SimulationRuntime) -> None:
        if self.completed:
            return
        by_time = self.duration_hours > 0 and runtime.clock.current_time >= self.duration_hours
        by_events = self.event_count > 0 and runtime.clock.event_counter >= self.event_count
        if by_time or by_events or (self.duration_hours == 0 and self.event_count == 0):
            self.completed = True
            self.completed_time = runtime.clock.current_time
            self.completed_event_counter = runtime.clock.event_counter
            self.metric_counter_baseline = dict(runtime.metrics.counters)
            self.metric_sample_baseline = len(runtime.metrics.samples)

    def filtered_counters(self, runtime: SimulationRuntime) -> dict[str, int]:
        if not self.enabled or not self.completed:
            return dict(runtime.metrics.counters)
        return {
            key: value - self.metric_counter_baseline.get(key, 0)
            for key, value in runtime.metrics.counters.items()
        }

    def snapshot(self) -> WarmupSnapshot:
        return WarmupSnapshot(
            enabled=self.enabled,
            completed=self.completed,
            completed_time=self.completed_time,
            completed_event_counter=self.completed_event_counter,
            metric_counter_baseline=dict(self.metric_counter_baseline),
            metric_sample_baseline=self.metric_sample_baseline,
        )
