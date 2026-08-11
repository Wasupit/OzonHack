"""Optimization constraint evaluation runtime."""

from __future__ import annotations

from typing import Any, Mapping

from optimization.models import (
    ConstraintSeverity,
    ConstraintStatus,
    ConstraintViolation,
    OptimizationConstraint,
    OptimizationConstraintType,
)


OFFICIAL_FIXED_DEFAULTS: dict[str, Any] = {
    "items_per_hour": 100000.0,
    "items_per_kty": 27,
    "kty_per_pallet": 20,
    "destination_count": 400,
    "kty_reuse_ratio": 0.80,
    "kty_damage_ratio": 0.20,
    "kty_length_mm": 600,
    "kty_width_mm": 400,
    "kty_height_mm": 400,
    "kty_max_weight_kg": 30.0,
    "item_max_weight_kg": 10.0,
    "outbound_gate_count": 24,
    "kty_pallets_per_truck": 16,
    "truck_cycle_hours": 2.0,
}


class OptimizationConstraintRuntime:
    """Evaluates hard and soft optimization constraints."""

    def evaluate_configuration(
        self,
        configuration: Mapping[str, Any],
        constraints: tuple[OptimizationConstraint, ...],
    ) -> tuple[ConstraintStatus, tuple[ConstraintViolation, ...]]:
        return self._evaluate_values(configuration, constraints)

    def evaluate_result(
        self,
        result: object,
        constraints: tuple[OptimizationConstraint, ...],
        objective_values: Mapping[str, float],
    ) -> tuple[ConstraintStatus, tuple[ConstraintViolation, ...]]:
        values = {**dict(getattr(result, "configuration", {})), **dict(objective_values)}
        values.update(
            {
                "simulation_completed": getattr(result, "status", None).value == "completed" if getattr(result, "status", None) else False,
                "validation_status": getattr(result, "validation", {}).get("validation_status"),
                "active_reservations": 0 if getattr(result, "validation", {}).get("validation_status") == "passed" else 1,
                "engineering_score": getattr(result, "engineering_score", 0.0),
            }
        )
        return self._evaluate_values(values, constraints)

    def official_fixed_violations(
        self,
        configuration_overrides: Mapping[str, Any],
        variable_names: set[str],
    ) -> tuple[ConstraintViolation, ...]:
        violations: list[ConstraintViolation] = []
        for key, required in OFFICIAL_FIXED_DEFAULTS.items():
            if key in configuration_overrides and key not in variable_names and configuration_overrides[key] != required:
                violations.append(
                    ConstraintViolation(
                        constraint_id=f"official-fixed-{key}",
                        parameter=key,
                        actual_value=configuration_overrides[key],
                        required_value=required,
                        severity=ConstraintSeverity.HARD,
                        status=ConstraintStatus.HARD_CONSTRAINT_VIOLATED,
                        explanation=f"{key} is an official fixed parameter unless declared as a decision variable.",
                    )
                )
        return tuple(violations)

    def default_constraints(self) -> tuple[OptimizationConstraint, ...]:
        return (
            OptimizationConstraint("sorter-count-range", "sorter_count", OptimizationConstraintType.RANGE, lower_bound=1, upper_bound=20),
            OptimizationConstraint("operator-count-range", "operator_count", OptimizationConstraintType.RANGE, lower_bound=1, upper_bound=500),
            OptimizationConstraint("robot-count-range", "robot_count", OptimizationConstraintType.RANGE, lower_bound=0, upper_bound=200),
            OptimizationConstraint("outbound-gates-fixed", "outbound_gate_count", OptimizationConstraintType.FIXED_VALUE, value=24),
            OptimizationConstraint("truck-cycle-fixed", "truck_cycle_hours", OptimizationConstraintType.FIXED_VALUE, value=2.0),
            OptimizationConstraint("buffer-positive", "default_buffer_capacity", OptimizationConstraintType.LOWER_BOUND, lower_bound=1),
            OptimizationConstraint("queue-positive", "operation_queue_capacity", OptimizationConstraintType.LOWER_BOUND, lower_bound=1),
            OptimizationConstraint("simulation-complete", "simulation_completed", OptimizationConstraintType.VALIDATION_REQUIRED, value=True),
            OptimizationConstraint("validation-passed", "validation_status", OptimizationConstraintType.FIXED_VALUE, value="passed"),
        )

    def _evaluate_values(
        self,
        values: Mapping[str, Any],
        constraints: tuple[OptimizationConstraint, ...],
    ) -> tuple[ConstraintStatus, tuple[ConstraintViolation, ...]]:
        violations: list[ConstraintViolation] = []
        for constraint in constraints:
            actual = values.get(constraint.parameter)
            if not self._satisfied(actual, constraint):
                violations.append(self._violation(actual, constraint))
        return self._status(violations), tuple(violations)

    def _satisfied(self, actual: Any, constraint: OptimizationConstraint) -> bool:
        if constraint.constraint_type == OptimizationConstraintType.LOWER_BOUND:
            return actual is not None and float(actual) >= float(constraint.lower_bound)
        if constraint.constraint_type == OptimizationConstraintType.UPPER_BOUND:
            return actual is not None and float(actual) <= float(constraint.upper_bound)
        if constraint.constraint_type == OptimizationConstraintType.RANGE:
            return actual is not None and float(constraint.lower_bound) <= float(actual) <= float(constraint.upper_bound)
        if constraint.constraint_type == OptimizationConstraintType.ALLOWED_VALUES:
            return actual in constraint.allowed_values
        if constraint.constraint_type == OptimizationConstraintType.FIXED_VALUE:
            return actual == constraint.value
        if constraint.constraint_type in {
            OptimizationConstraintType.CAPACITY_LIMIT,
            OptimizationConstraintType.BUDGET_PROXY,
            OptimizationConstraintType.AREA_PROXY,
            OptimizationConstraintType.RESOURCE_LIMIT,
        }:
            upper = constraint.upper_bound if constraint.upper_bound is not None else constraint.value
            return actual is not None and float(actual) <= float(upper)
        if constraint.constraint_type == OptimizationConstraintType.PERFORMANCE_MINIMUM:
            lower = constraint.lower_bound if constraint.lower_bound is not None else constraint.value
            return actual is not None and float(actual) >= float(lower)
        if constraint.constraint_type == OptimizationConstraintType.VALIDATION_REQUIRED:
            return bool(actual) is bool(constraint.value)
        return True

    def _violation(self, actual: Any, constraint: OptimizationConstraint) -> ConstraintViolation:
        if constraint.constraint_type == OptimizationConstraintType.RANGE:
            required: object = (constraint.lower_bound, constraint.upper_bound)
        elif constraint.allowed_values:
            required = constraint.allowed_values
        elif constraint.lower_bound is not None:
            required = constraint.lower_bound
        elif constraint.upper_bound is not None:
            required = constraint.upper_bound
        else:
            required = constraint.value
        status = (
            ConstraintStatus.HARD_CONSTRAINT_VIOLATED
            if constraint.severity == ConstraintSeverity.HARD
            else ConstraintStatus.SOFT_CONSTRAINT_VIOLATED
        )
        return ConstraintViolation(
            constraint.constraint_id,
            constraint.parameter,
            actual,
            required,
            constraint.severity,
            status,
            f"{constraint.parameter}={actual!r} violates {constraint.constraint_type.value} requirement {required!r}.",
        )

    def _status(self, violations: list[ConstraintViolation]) -> ConstraintStatus:
        if not violations:
            return ConstraintStatus.FEASIBLE
        if any(violation.severity == ConstraintSeverity.HARD for violation in violations):
            return ConstraintStatus.HARD_CONSTRAINT_VIOLATED
        return ConstraintStatus.SOFT_CONSTRAINT_VIOLATED
