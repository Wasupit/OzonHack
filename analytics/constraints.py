"""Constraint detection runtime."""

from __future__ import annotations

from analytics.aggregator import AggregatedAnalyticsData, QueueAnalyticsSource, ResourceAnalyticsSource
from analytics.models import EngineeringConstraint, Severity


class ConstraintRuntime:
    """Detects finite resource, queue, buffer and truck/gate limitations."""

    def detect(self, data: AggregatedAnalyticsData) -> tuple[EngineeringConstraint, ...]:
        constraints: list[EngineeringConstraint] = []
        for queue in data.queues.values():
            if queue.capacity is not None:
                constraints.append(self._queue_constraint(queue, data.duration_hours))
        for resource in data.resources.values():
            constraints.append(self._resource_constraint(resource, data.duration_hours))
        constraints.append(self._truck_constraint(data))
        return tuple(sorted(constraints, key=lambda item: (-item.impact, item.constraint_id)))

    def _queue_constraint(self, queue: QueueAnalyticsSource, duration: float) -> EngineeringConstraint:
        severity = Severity.LOW
        impact = min(1.0, max(queue.utilization, queue.overflow_count / 10.0, queue.growth / max(1.0, queue.capacity or 1)))
        if queue.overflow_count > 0:
            severity = Severity.CRITICAL
            impact = max(impact, 0.95)
        elif queue.utilization >= 0.90:
            severity = Severity.HIGH
        elif queue.utilization >= 0.70 or queue.growth > 0:
            severity = Severity.MEDIUM
        source_type = "buffer" if queue.queue_type == "buffer" else "queue"
        return EngineeringConstraint(
            constraint_id=f"constraint-{source_type}-{queue.queue_id}",
            constraint_type=f"finite_{source_type}",
            source_id=queue.queue_id,
            source_type=source_type,
            severity=severity,
            impact=impact,
            confidence=0.90 if queue.overflow_count else 0.75,
            start_time=0.0,
            end_time=duration,
            duration=duration,
            affected_processes=(self._process_from_queue(queue.queue_id),),
            affected_resources=(),
            affected_kpi=("queue_waiting_time", "warehouse_throughput"),
            evidence=queue.to_dict(),
        )

    def _resource_constraint(self, resource: ResourceAnalyticsSource, duration: float) -> EngineeringConstraint:
        severity = Severity.LOW
        impact = min(1.0, resource.utilization)
        if resource.state in {"failed", "repair"}:
            severity = Severity.CRITICAL
            impact = 1.0
        elif resource.utilization >= 0.95:
            severity = Severity.CRITICAL
        elif resource.utilization >= 0.85:
            severity = Severity.HIGH
        elif resource.utilization >= 0.65:
            severity = Severity.MEDIUM
        return EngineeringConstraint(
            constraint_id=f"constraint-resource-{resource.resource_id}",
            constraint_type="finite_resource",
            source_id=resource.resource_id,
            source_type=resource.resource_type,
            severity=severity,
            impact=impact,
            confidence=0.85,
            start_time=0.0,
            end_time=duration,
            duration=duration,
            affected_processes=(resource.resource_type,),
            affected_resources=(resource.resource_id,),
            affected_kpi=("resource_busy_time", "resource_waiting_time", "warehouse_throughput"),
            evidence=resource.to_dict(),
        )

    def _truck_constraint(self, data: AggregatedAnalyticsData) -> EngineeringConstraint:
        truck_fill = data.warehouse_counts.get("truck_fill_percent", 0.0)
        impact = min(1.0, truck_fill / 100.0)
        severity = Severity.HIGH if truck_fill >= 95.0 else Severity.MEDIUM if truck_fill >= 75.0 else Severity.LOW
        return EngineeringConstraint(
            constraint_id="constraint-outbound-truck-cycle",
            constraint_type="finite_truck_cycle",
            source_id="outbound_truck_cycle",
            source_type="truck",
            severity=severity,
            impact=impact,
            confidence=0.80,
            start_time=0.0,
            end_time=data.duration_hours,
            duration=data.duration_hours,
            affected_processes=("outbound", "truck_loading"),
            affected_resources=tuple(resource.resource_id for resource in data.resources.values() if resource.resource_type == "outbound_gate"),
            affected_kpi=("truck_fill_percent", "trucks_per_hour", "warehouse_throughput"),
            evidence={
                "truck_fill_percent": truck_fill,
                "truck_equivalents_required": data.warehouse_counts.get("truck_equivalents_required", 0.0),
                "truck_dispatch_events": data.warehouse_counts.get("truck_dispatch_events", 0.0),
            },
        )

    def _process_from_queue(self, queue_id: str) -> str:
        if queue_id.startswith("operation-queue-"):
            return queue_id.removeprefix("operation-queue-")
        if queue_id.startswith("warehouse-buffer-"):
            return queue_id.removeprefix("warehouse-buffer-")
        return queue_id
