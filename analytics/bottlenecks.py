"""Bottleneck detection and ranking runtime."""

from __future__ import annotations

from analytics.aggregator import AggregatedAnalyticsData
from analytics.models import Bottleneck, BottleneckKind, EngineeringConstraint, Severity


class BottleneckRuntime:
    """Ranks bottlenecks using utilization, waiting, blocking and queue growth."""

    def detect(
        self,
        data: AggregatedAnalyticsData,
        constraints: tuple[EngineeringConstraint, ...],
    ) -> tuple[Bottleneck, ...]:
        candidates = [constraint for constraint in constraints if constraint.severity != Severity.LOW or constraint.impact > 0.05]
        ranked = sorted(candidates, key=lambda item: (-self._impact_score(data, item), item.constraint_id))
        bottlenecks: list[Bottleneck] = []
        for rank, constraint in enumerate(ranked, start=1):
            score = self._impact_score(data, constraint)
            kind = self._kind(score, constraint)
            peak_time = self._peak_time(data, constraint)
            bottlenecks.append(
                Bottleneck(
                    bottleneck_id=f"bottleneck-{rank:03d}",
                    kind=kind,
                    source_id=constraint.source_id,
                    source_type=constraint.source_type,
                    rank=rank,
                    impact_score=score,
                    confidence=constraint.confidence,
                    start_time=constraint.start_time,
                    peak_time=peak_time,
                    recovery_time=data.duration_hours if kind == BottleneckKind.TRANSIENT else None,
                    finish_time=data.duration_hours if kind in {BottleneckKind.TRANSIENT, BottleneckKind.HISTORICAL} else None,
                    constraints=(constraint.constraint_id,),
                    affected_kpi=constraint.affected_kpi,
                    explanation=self._explain(constraint, score),
                    evidence=constraint.evidence,
                )
            )
        return tuple(bottlenecks)

    def current(self, bottlenecks: tuple[Bottleneck, ...]) -> Bottleneck | None:
        for bottleneck in bottlenecks:
            if bottleneck.kind in {BottleneckKind.CURRENT, BottleneckKind.PERSISTENT}:
                return bottleneck
        return bottlenecks[0] if bottlenecks else None

    def _impact_score(self, data: AggregatedAnalyticsData, constraint: EngineeringConstraint) -> float:
        waiting = self._sample_mean(data, "queue_wait_time") + self._sample_mean(data, "resource_wait_time")
        blocking = self._sample_mean(data, "blocking_time")
        starvation = self._sample_mean(data, "starvation_time")
        delay_component = min(0.25, waiting + blocking + starvation)
        propagation = min(0.20, len(constraint.affected_kpi) * 0.05 + len(constraint.affected_resources) * 0.01)
        return min(1.0, constraint.impact * 0.70 + delay_component + propagation)

    def _kind(self, score: float, constraint: EngineeringConstraint) -> BottleneckKind:
        if constraint.severity == Severity.CRITICAL:
            return BottleneckKind.CURRENT
        if score >= 0.75:
            return BottleneckKind.PERSISTENT
        if score >= 0.40:
            return BottleneckKind.HISTORICAL
        if score >= 0.15:
            return BottleneckKind.TRANSIENT
        return BottleneckKind.POTENTIAL

    def _peak_time(self, data: AggregatedAnalyticsData, constraint: EngineeringConstraint) -> float:
        if constraint.source_type == "queue":
            records = [record.simulation_time for record in data.operation_records if record.queue_id == constraint.source_id]
            return max(records) if records else data.duration_hours
        return data.duration_hours

    def _sample_mean(self, data: AggregatedAnalyticsData, metric_id: str) -> float:
        values = data.metric_values(metric_id)
        return sum(values) / len(values) if values else 0.0

    def _explain(self, constraint: EngineeringConstraint, score: float) -> str:
        if constraint.source_type in {"queue", "buffer"}:
            return f"{constraint.source_id} limits flow through finite capacity, queue growth, waiting, or overflow; impact score {score:.3f}."
        if constraint.source_type == "truck":
            return f"Outbound truck cycle constrains shipped flow; impact score {score:.3f}."
        return f"{constraint.source_id} utilization or state limits downstream throughput; impact score {score:.3f}."
