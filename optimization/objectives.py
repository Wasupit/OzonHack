"""Objective evaluation runtime."""

from __future__ import annotations

from statistics import pstdev
from typing import Any, Mapping

from experiments import ExperimentResult
from optimization.models import ObjectiveDirection, ObjectiveType, OptimizationObjective


class ObjectiveRuntime:
    """Computes machine-readable objective values and weighted score."""

    DEFAULT_WEIGHTED_OBJECTIVES = (
        OptimizationObjective("engineering", ObjectiveType.MAXIMIZE_ENGINEERING_SCORE, ObjectiveDirection.MAXIMIZE, 0.35),
        OptimizationObjective("throughput", ObjectiveType.MAXIMIZE_THROUGHPUT, ObjectiveDirection.MAXIMIZE, 0.20),
        OptimizationObjective("cycle_time", ObjectiveType.MINIMIZE_CYCLE_TIME, ObjectiveDirection.MINIMIZE, 0.15),
        OptimizationObjective("queue_wait", ObjectiveType.MINIMIZE_QUEUE_WAIT, ObjectiveDirection.MINIMIZE, 0.10),
        OptimizationObjective("resource_balance", ObjectiveType.MAXIMIZE_RESOURCE_BALANCE, ObjectiveDirection.MAXIMIZE, 0.10),
        OptimizationObjective("outbound", ObjectiveType.MAXIMIZE_TRUCK_FILL, ObjectiveDirection.MAXIMIZE, 0.10),
    )

    def evaluate(
        self,
        result: ExperimentResult,
        objectives: tuple[OptimizationObjective, ...],
    ) -> tuple[dict[str, float], float]:
        objective_values: dict[str, float] = {}
        total_weight = sum(objective.weight for objective in objectives) or 1.0
        weighted_score = 0.0
        for objective in objectives:
            raw_value = self.value_for(result, objective)
            normalized = self.normalized_score(raw_value, objective, result=result)
            objective_values[objective.objective_id] = raw_value
            weighted_score += normalized * objective.weight
        return objective_values, weighted_score / total_weight

    def value_for(self, result: ExperimentResult, objective: OptimizationObjective) -> float:
        config = result.configuration
        objective_type = objective.objective_type
        if objective_type == ObjectiveType.MAXIMIZE_ENGINEERING_SCORE:
            return result.engineering_score
        if objective_type in {ObjectiveType.MAXIMIZE_THROUGHPUT, ObjectiveType.MAXIMIZE_ITEMS_COMPLETED}:
            metric = "items_per_hour" if objective_type == ObjectiveType.MAXIMIZE_THROUGHPUT else "completed_items"
            return result.kpi_value(metric)
        if objective_type == ObjectiveType.MAXIMIZE_TRUCKS_DEPARTED:
            return result.kpi_value("completed_trucks")
        if objective_type == ObjectiveType.MAXIMIZE_TRUCK_FILL:
            return result.kpi_value("truck_fill_percent")
        if objective_type == ObjectiveType.MAXIMIZE_RESOURCE_BALANCE:
            return self._resource_balance(result.analytics)
        if objective_type == ObjectiveType.MAXIMIZE_AUTOMATION_SCORE:
            return self._automation_score(config)
        if objective_type == ObjectiveType.MINIMIZE_CYCLE_TIME:
            return result.kpi_value("cycle_time")
        if objective_type == ObjectiveType.MINIMIZE_LEAD_TIME:
            return result.kpi_value("lead_time")
        if objective_type == ObjectiveType.MINIMIZE_QUEUE_WAIT:
            return result.kpi_value("queue_waiting_time")
        if objective_type == ObjectiveType.MINIMIZE_RESOURCE_WAIT:
            return result.kpi_value("resource_waiting_time")
        if objective_type == ObjectiveType.MINIMIZE_BLOCKING_TIME:
            return result.kpi_value("blocking_time")
        if objective_type == ObjectiveType.MINIMIZE_STARVATION_TIME:
            return result.kpi_value("starvation_time")
        if objective_type == ObjectiveType.MINIMIZE_BUFFER_OVERFLOW:
            return self._overflow_count(result.analytics)
        if objective_type == ObjectiveType.MINIMIZE_REQUIRED_OPERATORS:
            return float(config.get("operator_count", 0))
        if objective_type == ObjectiveType.MINIMIZE_RESOURCE_COUNT:
            return self._resource_count(config)
        if objective_type == ObjectiveType.MINIMIZE_FLOOR_AREA_PROXY:
            return self._floor_area_proxy(config)
        if objective_type == ObjectiveType.MINIMIZE_COST_PROXY:
            return self._cost_proxy(config)
        if objective_type == ObjectiveType.MINIMIZE_ENERGY_PROXY:
            return self._energy_proxy(config)
        if objective_type == ObjectiveType.TARGET_GATE_UTILIZATION:
            return result.kpi_value("gate_utilization")
        if objective_type == ObjectiveType.TARGET_SORTER_UTILIZATION:
            return result.kpi_value("sorter_utilization")
        if objective_type == ObjectiveType.TARGET_OPERATOR_UTILIZATION:
            return result.kpi_value("operator_utilization")
        return 0.0

    def normalized_score(
        self,
        value: float,
        objective: OptimizationObjective,
        *,
        result: ExperimentResult | None = None,
    ) -> float:
        if objective.direction == ObjectiveDirection.MAXIMIZE:
            reference = objective.metadata.get("normalization_reference")
            if reference is None and objective.objective_type == ObjectiveType.MAXIMIZE_THROUGHPUT and result is not None:
                reference = result.configuration.get("items_per_hour", 100000.0)
            if reference is None and objective.objective_type in {
                ObjectiveType.MAXIMIZE_ENGINEERING_SCORE,
                ObjectiveType.MAXIMIZE_TRUCK_FILL,
            }:
                reference = 100.0
            if reference is not None and float(reference) > 0:
                return self._bounded(value / float(reference))
            if 0.0 <= value <= 1.0:
                return value
            return value / (1.0 + max(0.0, value))
        if objective.direction == ObjectiveDirection.MINIMIZE:
            return 1.0 / (1.0 + max(0.0, value))
        if objective.direction == ObjectiveDirection.TARGET:
            target = objective.target_value if objective.target_value is not None else 0.85
            return 1.0 / (1.0 + abs(value - target))
        if objective.direction == ObjectiveDirection.CONSTRAIN:
            return 1.0 if value else 0.0
        return 0.0

    def default_weighted_objectives(self) -> tuple[OptimizationObjective, ...]:
        return self.DEFAULT_WEIGHTED_OBJECTIVES

    def _resource_balance(self, analytics: Mapping[str, Any]) -> float:
        resources = analytics.get("report", {}).get("resource_summary", {}).get("resources", {}) if isinstance(analytics, Mapping) else {}
        values = [float(resource.get("utilization", 0.0)) for resource in resources.values() if isinstance(resource, Mapping)]
        if not values:
            return 0.0
        return max(0.0, 1.0 - pstdev(values))

    def _automation_score(self, config: Mapping[str, Any]) -> float:
        automated = sum(float(config.get(field, 0.0)) for field in ("sorter_count", "robot_count", "conveyor_count"))
        manual = float(config.get("operator_count", 0.0))
        return automated / (automated + manual) if automated + manual > 0 else 0.0

    def _overflow_count(self, analytics: Mapping[str, Any]) -> float:
        queues = analytics.get("report", {}).get("queue_summary", {}).get("queues", {}) if isinstance(analytics, Mapping) else {}
        return sum(float(queue.get("overflow_count", 0.0)) for queue in queues.values() if isinstance(queue, Mapping))

    def _resource_count(self, config: Mapping[str, Any]) -> float:
        return sum(
            float(config.get(field, 0.0))
            for field in (
                "sorter_count",
                "operator_count",
                "robot_count",
                "conveyor_count",
                "box_opener_count",
                "box_closer_count",
                "box_former_count",
                "waste_removal_count",
                "exception_station_count",
                "outbound_gate_count",
            )
        )

    def _floor_area_proxy(self, config: Mapping[str, Any]) -> float:
        return self._resource_count(config) * 10.0 + float(config.get("default_buffer_capacity", 0.0)) * 0.02

    def _cost_proxy(self, config: Mapping[str, Any]) -> float:
        return (
            float(config.get("sorter_count", 0.0)) * 100.0
            + float(config.get("robot_count", 0.0)) * 30.0
            + float(config.get("operator_count", 0.0)) * 1.0
            + float(config.get("outbound_gate_count", 0.0)) * 20.0
        )

    def _energy_proxy(self, config: Mapping[str, Any]) -> float:
        return (
            float(config.get("sorter_count", 0.0)) * 12.0
            + float(config.get("robot_count", 0.0)) * 2.0
            + float(config.get("conveyor_count", 0.0)) * 4.0
        )

    def _bounded(self, value: float) -> float:
        return max(0.0, min(1.0, value))
