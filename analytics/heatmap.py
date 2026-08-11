"""Heatmap data generation without graphics."""

from __future__ import annotations

from analytics.aggregator import AggregatedAnalyticsData
from analytics.models import HeatmapDataset


class HeatmapRuntime:
    """Creates heatmap datasets for future frontend consumption."""

    def generate(self, data: AggregatedAnalyticsData) -> tuple[HeatmapDataset, ...]:
        return (
            HeatmapDataset("queue", "utilization", tuple(self._queue_cell(queue) for queue in data.queues.values() if queue.queue_type == "operation")),
            HeatmapDataset("buffer", "occupancy", tuple(self._buffer_cell(queue) for queue in data.queues.values() if queue.queue_type == "buffer")),
            HeatmapDataset("sorter", "utilization", tuple(self._resource_cell(resource) for resource in data.resources.values() if resource.resource_type == "sorter")),
            HeatmapDataset("operator", "utilization", tuple(self._resource_cell(resource) for resource in data.resources.values() if resource.resource_type == "operator")),
            HeatmapDataset("robot", "utilization", tuple(self._resource_cell(resource) for resource in data.resources.values() if resource.resource_type == "robot")),
            HeatmapDataset("gate", "utilization", tuple(self._resource_cell(resource) for resource in data.resources.values() if resource.resource_type == "outbound_gate")),
            HeatmapDataset("travel", "duration", self._travel_cells(data)),
            HeatmapDataset("destination", "items", tuple({"id": destination, "value": load} for destination, load in sorted(data.destination_loads.items()))),
        )

    def _queue_cell(self, queue: object) -> dict[str, object]:
        return {
            "id": queue.queue_id,
            "value": queue.utilization,
            "current_size": queue.current_size,
            "max_size": queue.max_size,
            "overflow_count": queue.overflow_count,
        }

    def _buffer_cell(self, queue: object) -> dict[str, object]:
        return {
            "id": queue.queue_id,
            "value": queue.current_size,
            "capacity": queue.capacity,
            "utilization": queue.utilization,
            "overflow_count": queue.overflow_count,
        }

    def _resource_cell(self, resource: object) -> dict[str, object]:
        return {
            "id": resource.resource_id,
            "type": resource.resource_type,
            "value": resource.utilization,
            "busy_time": resource.busy_time,
            "idle_time": resource.idle_time,
            "state": resource.state,
        }

    def _travel_cells(self, data: AggregatedAnalyticsData) -> tuple[dict[str, object], ...]:
        by_operation: dict[str, float] = {}
        for record in data.operation_records:
            if record.travel_duration > 0:
                by_operation[record.operation_type] = by_operation.get(record.operation_type, 0.0) + record.travel_duration
        return tuple({"id": operation, "value": duration} for operation, duration in sorted(by_operation.items()))
