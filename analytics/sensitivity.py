"""Sensitivity runtime; no optimization or Monte Carlo."""

from __future__ import annotations

from analytics.models import Bottleneck, Recommendation, SensitivityResult


class SensitivityRuntime:
    """Measures structural sensitivity of supported parameters."""

    SUPPORTED_PARAMETERS = (
        "sorter_count",
        "sorter_capacity_items_per_hour",
        "operator_count",
        "robot_count",
        "conveyor_count",
        "outbound_gate_count",
        "truck_cycle_hours",
        "truck_count",
        "buffer_capacity",
        "queue_capacity",
        "travel_time",
        "service_time",
        "packing_time",
        "closing_time",
        "opening_time",
        "exception_probability",
        "barcode_failure_probability",
        "nonsort_probability",
        "kty_reuse_ratio",
        "kty_damage_ratio",
    )

    def analyze(
        self,
        configuration: object,
        bottlenecks: tuple[Bottleneck, ...],
        recommendations: tuple[Recommendation, ...],
    ) -> tuple[SensitivityResult, ...]:
        targeted = {self._parameter_for(recommendation.recommendation_type): recommendation for recommendation in recommendations}
        results: list[SensitivityResult] = []
        for parameter in self.SUPPORTED_PARAMETERS:
            baseline = float(getattr(configuration, parameter, self._fallback_baseline(configuration, parameter)))
            modified = self._modified_value(parameter, baseline)
            recommendation = targeted.get(parameter)
            score = recommendation.impact * recommendation.confidence if recommendation else 0.0
            affected_kpi = recommendation.affected_kpi[0] if recommendation and recommendation.affected_kpi else self._default_kpi(parameter)
            improvement = score if modified >= baseline or parameter in {"truck_cycle_hours", "travel_time", "service_time", "packing_time", "closing_time", "opening_time"} else 0.0
            regression = 0.0 if improvement else score
            if parameter in {"truck_cycle_hours", "travel_time", "service_time", "packing_time", "closing_time", "opening_time"}:
                improvement = score
                regression = 0.0
            results.append(
                SensitivityResult(
                    parameter=parameter,
                    baseline=baseline,
                    modified_value=modified,
                    delta=modified - baseline,
                    affected_kpi=affected_kpi,
                    improvement=improvement,
                    regression=regression,
                    sensitivity_score=score,
                )
            )
        return tuple(sorted(results, key=lambda item: (-item.sensitivity_score, item.parameter)))

    def compare_parameter_delta(
        self,
        parameter: str,
        baseline_value: float,
        modified_value: float,
        baseline_kpi: float,
        modified_kpi: float,
        *,
        affected_kpi: str,
    ) -> SensitivityResult:
        delta = modified_value - baseline_value
        kpi_delta = modified_kpi - baseline_kpi
        denominator = abs(delta) if delta else 1.0
        score = abs(kpi_delta) / denominator
        return SensitivityResult(
            parameter=parameter,
            baseline=baseline_value,
            modified_value=modified_value,
            delta=delta,
            affected_kpi=affected_kpi,
            improvement=max(0.0, kpi_delta),
            regression=max(0.0, -kpi_delta),
            sensitivity_score=score,
            analysis_mode="scenario_delta",
        )

    def _parameter_for(self, recommendation_type: str) -> str:
        mapping = {
            "increase_sorter_count": "sorter_count",
            "increase_operator_count": "operator_count",
            "increase_robot_count": "robot_count",
            "increase_gate_count": "outbound_gate_count",
            "increase_truck_frequency": "truck_cycle_hours",
            "increase_buffer": "buffer_capacity",
            "increase_queue_capacity": "queue_capacity",
            "increase_waste_capacity": "buffer_capacity",
            "increase_exception_capacity": "exception_probability",
        }
        return mapping.get(recommendation_type, "service_time")

    def _fallback_baseline(self, configuration: object, parameter: str) -> float:
        if parameter == "buffer_capacity":
            return float(getattr(configuration, "default_buffer_capacity", 0))
        if parameter == "queue_capacity":
            return float(getattr(configuration, "operation_queue_capacity", 0))
        if parameter == "travel_time":
            return float(getattr(configuration, "conveyor_travel_time_hours", 0))
        if parameter == "service_time":
            return float(getattr(configuration, "sorting_service_time_hours", 0))
        if parameter == "packing_time":
            return float(getattr(configuration, "packing_service_time_hours", 0))
        if parameter == "closing_time":
            return float(getattr(configuration, "closing_service_time_hours", 0))
        if parameter == "opening_time":
            return float(getattr(configuration, "kty_opening_service_time_hours", 0))
        if parameter == "exception_probability":
            return float(getattr(configuration, "barcode_failure_probability", 0))
        if parameter == "truck_count":
            return float(getattr(configuration, "outbound_gate_count", 0))
        return 0.0

    def _modified_value(self, parameter: str, baseline: float) -> float:
        if parameter in {"truck_cycle_hours", "travel_time", "service_time", "packing_time", "closing_time", "opening_time"}:
            return baseline * 0.90
        if parameter in {"exception_probability", "barcode_failure_probability", "nonsort_probability", "kty_damage_ratio"}:
            return max(0.0, baseline * 0.90)
        return baseline * 1.10 if baseline else 1.0

    def _default_kpi(self, parameter: str) -> str:
        if "truck" in parameter or "gate" in parameter:
            return "trucks_per_hour"
        if "buffer" in parameter or "queue" in parameter:
            return "queue_waiting_time"
        if "time" in parameter:
            return "cycle_time"
        return "warehouse_throughput"
