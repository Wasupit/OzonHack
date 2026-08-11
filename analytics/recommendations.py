"""Recommendation runtime for engineering actions."""

from __future__ import annotations

from analytics.models import Bottleneck, Recommendation


class RecommendationRuntime:
    """Generates recommendations from detected bottlenecks and their evidence."""

    def generate(self, bottlenecks: tuple[Bottleneck, ...]) -> tuple[Recommendation, ...]:
        recommendations: list[Recommendation] = []
        for index, bottleneck in enumerate(bottlenecks[:10], start=1):
            recommendations.append(self._recommendation(index, bottleneck))
        return tuple(recommendations)

    def _recommendation(self, index: int, bottleneck: Bottleneck) -> Recommendation:
        recommendation_type = self._type_for(bottleneck)
        action = self._action_for(recommendation_type, bottleneck)
        gain = min(0.35, max(0.01, bottleneck.impact_score * 0.20))
        difficulty = "medium" if recommendation_type.startswith("increase") else "low"
        if bottleneck.source_type in {"outbound_gate", "truck"}:
            difficulty = "high"
        return Recommendation(
            recommendation_id=f"recommendation-{index:03d}",
            recommendation_type=recommendation_type,
            action=action,
            reason=bottleneck.explanation,
            expected_benefit="Engineering hypothesis: relieve the supporting constraint, then measure the KPI delta in a controlled experiment.",
            estimated_gain=gain,
            confidence=bottleneck.confidence,
            impact=bottleneck.impact_score,
            difficulty=difficulty,
            affected_kpi=bottleneck.affected_kpi,
            supporting_bottleneck=bottleneck.bottleneck_id,
            evidence_type="heuristic_impact_proxy_not_measured_gain",
        )

    def _type_for(self, bottleneck: Bottleneck) -> str:
        if bottleneck.source_type == "buffer":
            return "increase_buffer"
        if bottleneck.source_type == "queue":
            return "increase_queue_capacity"
        if bottleneck.source_type == "truck":
            return "increase_truck_frequency"
        if bottleneck.source_type == "outbound_gate":
            return "increase_gate_count"
        if bottleneck.source_type == "robot":
            return "increase_robot_count"
        if bottleneck.source_type == "operator":
            return "increase_operator_count"
        if bottleneck.source_type == "sorter":
            return "increase_sorter_count"
        if bottleneck.source_type == "waste_removal":
            return "increase_waste_capacity"
        if bottleneck.source_type == "exception_station":
            return "increase_exception_capacity"
        return "future_optimization_hook"

    def _action_for(self, recommendation_type: str, bottleneck: Bottleneck) -> str:
        target = bottleneck.source_id
        if recommendation_type == "increase_buffer":
            return f"Increase finite capacity or drain rate for buffer {target}."
        if recommendation_type == "increase_queue_capacity":
            return f"Increase capacity or service rate for queue {target}."
        if recommendation_type == "increase_truck_frequency":
            return "Reduce truck cycle, add truck waves, or improve loading regularity."
        if recommendation_type == "increase_gate_count":
            return f"Increase available outbound gate capacity for {target}."
        if recommendation_type.startswith("increase_"):
            return f"Increase available {bottleneck.source_type} capacity around {target}."
        return f"Send {target} to future optimization with this bottleneck as an objective."
