"""Aggregates runtime, timeline and warehouse state into analytics inputs."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

from warehouse.lifecycle import ItemState, KTYState, PalletState, TruckState


@dataclass(frozen=True, slots=True)
class QueueAnalyticsSource:
    queue_id: str
    queue_type: str
    current_size: int
    capacity: int | None
    enqueued_count: int
    dequeued_count: int
    overflow_count: int
    max_size: int
    average_wait_time: float
    growth: int
    utilization: float

    def to_dict(self) -> dict[str, object]:
        return {
            "queue_id": self.queue_id,
            "queue_type": self.queue_type,
            "current_size": self.current_size,
            "capacity": self.capacity,
            "enqueued_count": self.enqueued_count,
            "dequeued_count": self.dequeued_count,
            "overflow_count": self.overflow_count,
            "max_size": self.max_size,
            "average_wait_time": self.average_wait_time,
            "growth": self.growth,
            "utilization": self.utilization,
        }


@dataclass(frozen=True, slots=True)
class ResourceAnalyticsSource:
    resource_id: str
    resource_type: str
    state: str
    capacity: int
    occupied_capacity: int
    busy_time: float
    idle_time: float
    utilization: float
    reservation_count: int
    release_count: int
    execution_count: int

    def to_dict(self) -> dict[str, object]:
        return {
            "resource_id": self.resource_id,
            "resource_type": self.resource_type,
            "state": self.state,
            "capacity": self.capacity,
            "occupied_capacity": self.occupied_capacity,
            "busy_time": self.busy_time,
            "idle_time": self.idle_time,
            "utilization": self.utilization,
            "reservation_count": self.reservation_count,
            "release_count": self.release_count,
            "execution_count": self.execution_count,
        }


@dataclass(frozen=True, slots=True)
class AggregatedAnalyticsData:
    duration_hours: float
    counters: Mapping[str, int]
    metric_series: Mapping[str, tuple[object, ...]]
    queues: Mapping[str, QueueAnalyticsSource]
    resources: Mapping[str, ResourceAnalyticsSource]
    warehouse_counts: Mapping[str, float]
    destination_loads: Mapping[str, float]
    operation_records: tuple[object, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        object.__setattr__(self, "counters", MappingProxyType(dict(self.counters)))
        object.__setattr__(self, "metric_series", MappingProxyType({key: tuple(value) for key, value in self.metric_series.items()}))
        object.__setattr__(self, "queues", MappingProxyType(dict(self.queues)))
        object.__setattr__(self, "resources", MappingProxyType(dict(self.resources)))
        object.__setattr__(self, "warehouse_counts", MappingProxyType(dict(self.warehouse_counts)))
        object.__setattr__(self, "destination_loads", MappingProxyType(dict(self.destination_loads)))
        object.__setattr__(self, "operation_records", tuple(self.operation_records))

    def metric_values(self, metric_id: str, *, since_time: float | None = None) -> tuple[float, ...]:
        samples = self.metric_series.get(metric_id, ())
        if since_time is None:
            return tuple(float(sample.value) for sample in samples)
        return tuple(float(sample.value) for sample in samples if float(sample.simulation_time) >= since_time)

    def destination_hot_cold(self, *, hot_count: int = 10) -> dict[str, object]:
        ranked = sorted(self.destination_loads.items(), key=lambda item: (-item[1], item[0]))
        return {
            "hot_destinations": tuple(ranked[:hot_count]),
            "cold_destinations": tuple(ranked[-hot_count:]) if ranked else (),
            "destination_count": len(self.destination_loads),
            "total_destination_load": sum(self.destination_loads.values()),
        }


class OperationalMetricsAggregator:
    """Builds analysis input without parsing logs or touching UI state."""

    def aggregate(self, runtime: object, domain: object, timeline: object) -> AggregatedAnalyticsData:
        duration = float(runtime.clock.current_time)
        series: dict[str, list[object]] = {}
        for sample in runtime.metrics.samples:
            series.setdefault(sample.metric_id, []).append(sample)
        queues = {queue.queue_id: self._queue_source(queue) for queue in runtime.queues.queues()}
        resources = {
            resource.resource_id: self._resource_source(resource, domain.operational.statistics_snapshot(), duration)
            for resource in runtime.resources.resources()
        }
        destination_loads: dict[str, float] = {}
        for sample in series.get("destination_load", ()):
            destination_id = str(sample.tags.get("destination_id", "unknown"))
            destination_loads[destination_id] = destination_loads.get(destination_id, 0.0) + float(sample.value)
        return AggregatedAnalyticsData(
            duration_hours=duration,
            counters=dict(runtime.metrics.counters),
            metric_series={key: tuple(value) for key, value in series.items()},
            queues=queues,
            resources=resources,
            warehouse_counts=self._warehouse_counts(domain),
            destination_loads=destination_loads,
            operation_records=timeline.operational_entries,
        )

    def _queue_source(self, queue: object) -> QueueAnalyticsSource:
        stats = queue.statistics
        average_wait = stats.total_wait_time / stats.dequeued_count if stats.dequeued_count else 0.0
        utilization = queue.size / queue.capacity if queue.capacity else 0.0
        queue_type = "buffer" if queue.queue_id.startswith("warehouse-buffer") else "operation"
        if queue.queue_id.startswith("event"):
            queue_type = "event"
        return QueueAnalyticsSource(
            queue_id=queue.queue_id,
            queue_type=queue_type,
            current_size=queue.size,
            capacity=queue.capacity,
            enqueued_count=stats.enqueued_count,
            dequeued_count=stats.dequeued_count,
            overflow_count=stats.overflow_count,
            max_size=stats.max_size,
            average_wait_time=average_wait,
            growth=stats.enqueued_count - stats.dequeued_count,
            utilization=utilization,
        )

    def _resource_source(
        self,
        resource: object,
        operational_stats: Mapping[str, Mapping[str, float | int]],
        duration: float,
    ) -> ResourceAnalyticsSource:
        stats = operational_stats.get(resource.resource_id, {})
        busy_time = float(stats.get("busy_time", 0.0))
        idle_time = float(stats.get("idle_time", max(0.0, duration - busy_time)))
        utilization = busy_time / duration if duration > 0 else 0.0
        return ResourceAnalyticsSource(
            resource_id=resource.resource_id,
            resource_type=resource.resource_type,
            state=str(resource.state.value if hasattr(resource.state, "value") else resource.state),
            capacity=resource.capacity,
            occupied_capacity=resource.occupied_capacity,
            busy_time=busy_time,
            idle_time=idle_time,
            utilization=utilization,
            reservation_count=int(stats.get("reservation_count", 0)),
            release_count=int(stats.get("release_count", 0)),
            execution_count=int(stats.get("execution_count", 0)),
        )

    def _warehouse_counts(self, domain: object) -> dict[str, float]:
        state = domain.state
        completed_items = sum(
            batch.quantity
            for batch in state.item_batches.values()
            if batch.state == ItemState.COMPLETED.value
            and ("exception_decision" not in batch.attributes or batch.attributes.get("exception_recovered"))
        )
        exception_items = sum(
            batch.quantity
            for batch in state.item_batches.values()
            if batch.state == ItemState.COMPLETED.value
            and "exception_decision" in batch.attributes
            and not batch.attributes.get("exception_recovered")
        )
        created_items = sum(batch.quantity for batch in state.item_batches.values())
        completed_outbound_pallets = tuple(
            pallet for pallet in state.outbound_pallets.values() if pallet.state == PalletState.COMPLETED.value
        )
        outbound_kty_ids = {
            str(kty_id)
            for pallet in completed_outbound_pallets
            for kty_id in pallet.attributes.get("kty_ids", ())
        }
        completed_kty = len(outbound_kty_ids)
        completed_pallets = len(completed_outbound_pallets)
        completed_trucks = tuple(truck for truck in state.trucks.values() if truck.state == TruckState.COMPLETED.value)
        truck_dispatch_events = len(completed_trucks)
        pallets_per_truck = max(1, int(domain.configuration.kty_pallets_per_truck))
        truck_capacity_equivalents = completed_pallets / pallets_per_truck
        truck_fill = 100.0 * completed_pallets / (truck_dispatch_events * pallets_per_truck) if truck_dispatch_events else 0.0
        fill_values = [
            float(kty.attributes.get("fill_count", 0.0))
            for kty in state.ktys.values()
            if "closure_reason" in kty.attributes
        ]
        pallet_count = max(1, len(state.outbound_pallets))
        return {
            "items_created": float(created_items),
            "items_completed": float(completed_items),
            "exception_items_completed": float(exception_items),
            "kty_created": float(sum(1 for kty in state.ktys.values() if kty.entity_type == "kty")),
            "kty_entities_created": float(len(state.ktys)),
            "kty_completed": float(completed_kty),
            "pallets_created": float(len(state.pallets)),
            "pallets_completed": float(completed_pallets),
            "trucks_created": float(len(state.trucks)),
            "truck_dispatch_events": float(truck_dispatch_events),
            "truck_equivalents_required": float(truck_dispatch_events),
            "truck_capacity_equivalents": float(truck_capacity_equivalents),
            "trucks_completed": float(truck_dispatch_events),
            "new_kty_created": float(sum(1 for kty in state.ktys.values() if kty.entity_type == "new_kty")),
            "damaged_kty_created": float(sum(1 for kty in state.ktys.values() if kty.entity_type == "damaged_kty")),
            "reusable_kty_created": float(sum(1 for kty in state.ktys.values() if kty.entity_type == "reusable_kty")),
            "average_kty_fill": sum(fill_values) / len(fill_values) if fill_values else 0.0,
            "maximum_kty_fill": max(fill_values) if fill_values else 0.0,
            "minimum_kty_fill": min(fill_values) if fill_values else 0.0,
            "truck_fill_percent": min(100.0, truck_fill),
            "pallet_fill_percent": min(100.0, 100.0 * completed_kty / (pallet_count * domain.configuration.kty_per_pallet)),
        }
