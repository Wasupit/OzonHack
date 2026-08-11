"""KPI runtime for business and operational indicators."""

from __future__ import annotations

from analytics.aggregator import AggregatedAnalyticsData
from analytics.models import KPIValue
from analytics.statistics import StatisticalRuntime


WINDOWS_HOURS: dict[str, float | None] = {
    "1_minute": 1.0 / 60.0,
    "5_minutes": 5.0 / 60.0,
    "15_minutes": 15.0 / 60.0,
    "30_minutes": 30.0 / 60.0,
    "1_hour": 1.0,
    "12_hours": 12.0,
    "24_hours": 24.0,
    "entire_simulation": None,
}

WINDOW_SPECS: dict[str, tuple[str, str]] = {
    "items_per_hour": ("processed_items", "rate"),
    "kty_per_hour": ("processed_kty", "rate"),
    "pallets_per_hour": ("processed_pallets", "rate"),
    "trucks_per_hour": ("processed_trucks", "rate"),
    "cycle_time": ("operation_duration", "mean"),
    "queue_waiting_time": ("queue_wait_time", "mean"),
    "resource_waiting_time": ("resource_wait_time", "mean"),
    "execution_time": ("execution_time", "mean"),
    "travel_time": ("travel_time", "mean"),
    "blocking_time": ("blocking_time", "mean"),
    "starvation_time": ("starvation_time", "mean"),
    "completed_trucks": ("processed_trucks", "sum"),
    "truck_dispatch_events": ("processed_trucks", "sum"),
    "completed_items": ("processed_items", "sum"),
    "completed_kty": ("processed_kty", "sum"),
    "warehouse_throughput": ("processed_items", "rate"),
}


class KPIRuntime:
    """Computes deterministic KPIs from aggregated runtime data."""

    def __init__(self, statistics: StatisticalRuntime | None = None) -> None:
        self.statistics = statistics or StatisticalRuntime()

    def compute(self, data: AggregatedAnalyticsData) -> dict[str, dict[str, object]]:
        duration = max(data.duration_hours, 1e-9)
        counts = data.warehouse_counts
        resource_busy = sum(resource.busy_time for resource in data.resources.values())
        resource_idle = sum(resource.idle_time for resource in data.resources.values())
        queue_occupancy = tuple(float(queue.current_size) for queue in data.queues.values())
        buffer_occupancy = tuple(float(queue.current_size) for queue in data.queues.values() if queue.queue_type == "buffer")
        empty_kty_queue = data.queues.get("warehouse-buffer-empty-kty")
        kpis: dict[str, tuple[float, str, str, tuple[float, ...]]] = {
            "items_per_hour": (counts["items_completed"] / duration, "items/hour", "warehouse_state", (counts["items_completed"] / duration,)),
            "kty_per_hour": (counts["kty_completed"] / duration, "kty/hour", "warehouse_state", (counts["kty_completed"] / duration,)),
            "pallets_per_hour": (counts["pallets_completed"] / duration, "pallets/hour", "warehouse_state", (counts["pallets_completed"] / duration,)),
            "trucks_per_hour": (counts["trucks_completed"] / duration, "trucks/hour", "warehouse_state", (counts["trucks_completed"] / duration,)),
            "cycle_time": (self._mean_metric(data, "operation_duration"), "hours", "metrics.operation_duration", data.metric_values("operation_duration")),
            "lead_time": (duration, "hours", "runtime.clock", (duration,)),
            "queue_waiting_time": (self._mean_metric(data, "queue_wait_time"), "hours", "metrics.queue_wait_time", data.metric_values("queue_wait_time")),
            "resource_waiting_time": (self._mean_metric(data, "resource_wait_time"), "hours", "metrics.resource_wait_time", data.metric_values("resource_wait_time")),
            "execution_time": (self._mean_metric(data, "execution_time"), "hours", "metrics.execution_time", data.metric_values("execution_time")),
            "travel_time": (self._mean_metric(data, "travel_time"), "hours", "metrics.travel_time", data.metric_values("travel_time")),
            "blocking_time": (self._mean_metric(data, "blocking_time"), "hours", "metrics.blocking_time", data.metric_values("blocking_time")),
            "starvation_time": (self._mean_metric(data, "starvation_time"), "hours", "metrics.starvation_time", data.metric_values("starvation_time")),
            "buffer_occupancy": (self._mean(buffer_occupancy), "entities", "runtime.queues", buffer_occupancy),
            "queue_occupancy": (self._mean(queue_occupancy), "entities", "runtime.queues", queue_occupancy),
            "sorter_utilization": (self._resource_type_utilization(data, "sorter"), "ratio", "resource_statistics", self._resource_type_values(data, "sorter")),
            "operator_utilization": (self._resource_type_utilization(data, "operator"), "ratio", "resource_statistics", self._resource_type_values(data, "operator")),
            "robot_utilization": (self._resource_type_utilization(data, "robot"), "ratio", "resource_statistics", self._resource_type_values(data, "robot")),
            "gate_utilization": (self._resource_type_utilization(data, "outbound_gate"), "ratio", "resource_statistics", self._resource_type_values(data, "outbound_gate")),
            "truck_utilization": (counts["truck_fill_percent"] / 100.0, "ratio", "warehouse_state", (counts["truck_fill_percent"] / 100.0,)),
            "empty_kty_availability": (float(empty_kty_queue.current_size if empty_kty_queue else 0), "kty", "warehouse-buffer-empty-kty", (float(empty_kty_queue.current_size if empty_kty_queue else 0),)),
            "new_kty_consumption": (counts["new_kty_created"], "kty", "warehouse_state", (counts["new_kty_created"],)),
            "waste_generation": (counts["damaged_kty_created"], "kty", "warehouse_state", (counts["damaged_kty_created"],)),
            "resource_busy_time": (resource_busy, "hours", "resource_statistics", (resource_busy,)),
            "resource_idle_time": (resource_idle, "hours", "resource_statistics", (resource_idle,)),
            "completed_trucks": (counts["trucks_completed"], "trucks", "warehouse_state", (counts["trucks_completed"],)),
            "truck_dispatch_events": (counts["truck_dispatch_events"], "events", "warehouse_state", (counts["truck_dispatch_events"],)),
            "truck_capacity_equivalents": (counts["truck_capacity_equivalents"], "truck equivalents", "warehouse_state", (counts["truck_capacity_equivalents"],)),
            "completed_pallets": (counts["pallets_completed"], "pallets", "warehouse_state", (counts["pallets_completed"],)),
            "completed_items": (counts["items_completed"], "items", "warehouse_state", (counts["items_completed"],)),
            "exception_items_completed": (counts["exception_items_completed"], "items", "warehouse_state", (counts["exception_items_completed"],)),
            "completed_kty": (counts["kty_completed"], "kty", "warehouse_state", (counts["kty_completed"],)),
            "average_kty_fill": (counts["average_kty_fill"], "items", "warehouse_state", (counts["average_kty_fill"],)),
            "average_pallet_fill": (counts["pallet_fill_percent"], "percent", "warehouse_state", (counts["pallet_fill_percent"],)),
            "truck_fill_percent": (counts["truck_fill_percent"], "percent", "warehouse_state", (counts["truck_fill_percent"],)),
            "warehouse_throughput": (counts["items_completed"] / duration, "items/hour", "warehouse_state", (counts["items_completed"] / duration,)),
            "outbound_sla": (1.0 if counts["trucks_completed"] > 0 else 0.0, "ratio", "warehouse_state", (1.0 if counts["trucks_completed"] > 0 else 0.0,)),
        }
        return {name: self._windowed(name, value, unit, source, values, data) for name, (value, unit, source, values) in kpis.items()}

    def _windowed(
        self,
        name: str,
        value: float,
        unit: str,
        source: str,
        values: tuple[float, ...],
        data: AggregatedAnalyticsData,
    ) -> dict[str, object]:
        windows: dict[str, object] = {}
        window_spec = WINDOW_SPECS.get(name)
        for window, hours in WINDOWS_HOURS.items():
            if hours is None:
                summary = self.statistics.summarize(values or (value,))
                windows[window] = KPIValue(name, value, unit, source, window, summary).to_dict()
                continue
            if window_spec is None:
                continue
            metric_id, aggregation = window_spec
            since = max(0.0, data.duration_hours - hours)
            window_values = data.metric_values(metric_id, since_time=since)
            summary = self.statistics.summarize(window_values)
            if aggregation == "mean":
                window_value = summary.mean
            elif aggregation == "sum":
                window_value = sum(window_values)
            else:
                observed_hours = max(data.duration_hours - since, 1e-9)
                window_value = sum(window_values) / observed_hours
            windows[window] = KPIValue(
                name,
                window_value,
                unit,
                f"metrics.{metric_id}",
                window,
                summary,
            ).to_dict()
        return windows

    def _mean_metric(self, data: AggregatedAnalyticsData, metric_id: str) -> float:
        return self._mean(data.metric_values(metric_id))

    def _mean(self, values: tuple[float, ...]) -> float:
        return sum(values) / len(values) if values else 0.0

    def _resource_type_values(self, data: AggregatedAnalyticsData, resource_type: str) -> tuple[float, ...]:
        return tuple(resource.utilization for resource in data.resources.values() if resource.resource_type == resource_type)

    def _resource_type_utilization(self, data: AggregatedAnalyticsData, resource_type: str) -> float:
        return self._mean(self._resource_type_values(data, resource_type))
