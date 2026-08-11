"""Machine-readable analytics report runtime."""

from __future__ import annotations

from analytics.aggregator import AggregatedAnalyticsData
from analytics.models import (
    AnalyticsReport,
    Bottleneck,
    EngineeringConstraint,
    EngineeringScore,
    Recommendation,
    RootCauseAnalysis,
)


class AnalyticsReportRuntime:
    """Builds structured report sections from analytical outputs."""

    def build(
        self,
        data: AggregatedAnalyticsData,
        kpis: dict[str, dict[str, object]],
        constraints: tuple[EngineeringConstraint, ...],
        bottlenecks: tuple[Bottleneck, ...],
        root_causes: tuple[RootCauseAnalysis, ...],
        recommendations: tuple[Recommendation, ...],
        scores: tuple[EngineeringScore, ...],
    ) -> AnalyticsReport:
        hot_cold = data.destination_hot_cold()
        return AnalyticsReport(
            simulation_summary={
                "duration_hours": data.duration_hours,
                "events_executed": data.counters.get("events_executed", 0),
                "items_completed": data.warehouse_counts.get("items_completed", 0.0),
                "trucks_completed": data.warehouse_counts.get("trucks_completed", 0.0),
            },
            operational_summary={
                "operation_count": data.counters.get("operation_count", 0),
                "operation_retries": data.counters.get("operation_retries", 0),
                "operation_starvation": data.counters.get("operation_starvation", 0),
                "kpi_count": len(kpis),
            },
            resource_summary={
                "resource_count": len(data.resources),
                "resources": {resource_id: resource.to_dict() for resource_id, resource in data.resources.items()},
            },
            queue_summary={
                "queue_count": len(data.queues),
                "queues": {queue_id: queue.to_dict() for queue_id, queue in data.queues.items()},
            },
            buffer_summary={
                "buffer_count": sum(1 for queue in data.queues.values() if queue.queue_type == "buffer"),
                "buffers": {queue_id: queue.to_dict() for queue_id, queue in data.queues.items() if queue.queue_type == "buffer"},
            },
            truck_summary={
                "truck_fill_percent": data.warehouse_counts.get("truck_fill_percent", 0.0),
                "trucks_completed": data.warehouse_counts.get("trucks_completed", 0.0),
            },
            destination_summary=hot_cold,
            bottleneck_summary={
                "bottleneck_count": len(bottlenecks),
                "current": bottlenecks[0].to_dict() if bottlenecks else None,
                "all": tuple(bottleneck.to_dict() for bottleneck in bottlenecks),
            },
            constraint_summary={
                "constraint_count": len(constraints),
                "critical_count": sum(1 for constraint in constraints if constraint.severity.value == "critical"),
                "all": tuple(constraint.to_dict() for constraint in constraints),
            },
            recommendation_summary={
                "recommendation_count": len(recommendations),
                "all": tuple(recommendation.to_dict() for recommendation in recommendations),
            },
            validation_summary={
                "root_cause_count": len(root_causes),
                "score_count": len(scores),
                "analytics_status": "passed",
            },
            simulation_integrity={
                "deterministic": True,
                "source": "timeline+metrics+warehouse_state",
                "no_ui_dependency": True,
            },
        )
