"""Engineering parameter source and validation runtime."""

from __future__ import annotations

from typing import Any, Mapping

from scientific_validation.confidence import ConfidenceRuntime
from scientific_validation.models import (
    DeviationSeverity,
    EngineeringParameter,
    ParameterSource,
    ValidationCategory,
    ValidationFinding,
    ValidationStatus,
)
from warehouse.configuration import WarehouseConfiguration


class ParameterValidationRuntime:
    """Validates official, derived and estimated engineering parameters."""

    OFFICIAL_BASELINE: Mapping[str, float | int] = {
        "items_per_hour": 100000.0,
        "items_per_kty": 27,
        "kty_per_pallet": 20,
        "destination_count": 400,
        "outbound_gate_count": 24,
        "kty_pallets_per_truck": 16,
        "truck_cycle_hours": 2.0,
        "kty_reuse_ratio": 0.80,
        "kty_damage_ratio": 0.20,
        "kty_length_mm": 600,
        "kty_width_mm": 400,
        "kty_height_mm": 400,
        "kty_max_weight_kg": 30.0,
        "item_max_weight_kg": 10.0,
    }

    def __init__(self, confidence: ConfidenceRuntime | None = None) -> None:
        self.confidence = confidence or ConfidenceRuntime()

    def default_parameters(self, configuration: WarehouseConfiguration | None = None) -> tuple[EngineeringParameter, ...]:
        config = configuration or WarehouseConfiguration.baseline()
        parameters: list[EngineeringParameter] = []
        for name, value in self.OFFICIAL_BASELINE.items():
            source = ParameterSource.ORGANIZER_ANSWER if name in {
                "outbound_gate_count",
                "kty_pallets_per_truck",
                "truck_cycle_hours",
                "kty_reuse_ratio",
                "kty_damage_ratio",
            } else ParameterSource.OFFICIAL_TASK
            parameters.append(
                self._parameter(
                    name=name,
                    value=getattr(config, name),
                    source=source,
                    unit=self._unit(name),
                    official=True,
                    derived=False,
                    estimate=False,
                    description=f"Official baseline parameter {name}.",
                    allowed_range=self._range(name),
                )
            )
        derived = {
            "kty_per_hour": config.items_per_hour / config.items_per_kty,
            "pallets_per_hour": (config.items_per_hour / config.items_per_kty) / config.kty_per_pallet,
            "outbound_capacity_items_per_hour": config.outbound_capacity_items_per_hour,
        }
        for name, value in derived.items():
            parameters.append(
                self._parameter(
                    name=name,
                    value=round(float(value), 4),
                    source=ParameterSource.DERIVED_EQUATION,
                    unit=self._unit(name),
                    official=False,
                    derived=True,
                    estimate=False,
                    description=f"Derived analytical parameter {name}.",
                    allowed_range=(0, 1_000_000),
                )
            )
        estimates = {
            "sorter_capacity_items_per_hour": config.sorter_capacity_items_per_hour,
            "operation_queue_capacity": config.operation_queue_capacity,
            "repair_time_hours": config.repair_time_hours,
        }
        for name, value in estimates.items():
            parameters.append(
                self._parameter(
                    name=name,
                    value=value,
                    source=ParameterSource.ENGINEERING_ESTIMATE,
                    unit=self._unit(name),
                    official=False,
                    derived=False,
                    estimate=True,
                    description=f"Engineering estimate parameter {name}.",
                    allowed_range=self._range(name),
                )
            )
        return tuple(parameters)

    def validate(
        self,
        parameters: tuple[EngineeringParameter, ...],
        configuration: WarehouseConfiguration | None = None,
    ) -> tuple[ValidationFinding, ...]:
        findings: list[ValidationFinding] = []
        seen: set[str] = set()
        config = configuration or WarehouseConfiguration.baseline()
        by_id = {parameter.parameter_id: parameter for parameter in parameters}
        for parameter in parameters:
            if parameter.parameter_id in seen:
                findings.append(self._finding("duplicate", parameter.parameter_id, "Duplicate parameter id.", DeviationSeverity.CRITICAL))
            seen.add(parameter.parameter_id)
            if parameter.source == ParameterSource.UNKNOWN:
                findings.append(self._finding("unknown-source", parameter.parameter_id, "Parameter source is unknown.", DeviationSeverity.CRITICAL))
            if parameter.allowed_range and isinstance(parameter.value, (int, float)):
                low, high = parameter.allowed_range
                if not low <= parameter.value <= high:
                    findings.append(self._finding("range", parameter.parameter_id, "Parameter value outside allowed range.", DeviationSeverity.CRITICAL))
        for name, official in self.OFFICIAL_BASELINE.items():
            parameter = by_id.get(name)
            if parameter is None:
                findings.append(self._finding("missing-official", name, "Official parameter is missing.", DeviationSeverity.CRITICAL))
                continue
            if getattr(config, name) != parameter.value:
                findings.append(self._finding("configuration-mismatch", name, "Parameter differs from configuration snapshot.", DeviationSeverity.CRITICAL))
            if getattr(config, name) != official:
                findings.append(self._finding("official-changed", name, "Official baseline parameter changed from source value.", DeviationSeverity.CRITICAL))
        expected_kty = config.items_per_hour / config.items_per_kty
        expected_pallets = expected_kty / config.kty_per_pallet
        expected_outbound = config.outbound_capacity_items_per_hour
        self._check_derived(findings, by_id, "kty_per_hour", expected_kty)
        self._check_derived(findings, by_id, "pallets_per_hour", expected_pallets)
        self._check_derived(findings, by_id, "outbound_capacity_items_per_hour", expected_outbound)
        if not findings:
            findings.append(
                ValidationFinding(
                    "parameter-validation-passed",
                    ValidationCategory.CONFIGURATION,
                    ValidationStatus.VERIFIED,
                    DeviationSeverity.EXCELLENT,
                    "All engineering parameters are sourced, ranged and internally consistent.",
                )
            )
        return tuple(findings)

    def _parameter(
        self,
        *,
        name: str,
        value: Any,
        source: ParameterSource,
        unit: str,
        official: bool,
        derived: bool,
        estimate: bool,
        description: str,
        allowed_range: tuple[float | int, float | int] | None,
    ) -> EngineeringParameter:
        return EngineeringParameter(
            parameter_id=name,
            name=name,
            symbol=name,
            value=value,
            unit=unit,
            source=source,
            confidence=self.confidence.confidence_for_source(source),
            validation_status=ValidationStatus.VERIFIED,
            official_flag=official,
            derived_flag=derived,
            engineering_estimate=estimate,
            allowed_range=allowed_range,
            description=description,
            evidence_id=f"evidence-{source.value}",
        )

    def _check_derived(
        self,
        findings: list[ValidationFinding],
        by_id: Mapping[str, EngineeringParameter],
        parameter_id: str,
        expected: float,
    ) -> None:
        parameter = by_id.get(parameter_id)
        if parameter is None:
            findings.append(self._finding("missing-derived", parameter_id, "Derived parameter is missing.", DeviationSeverity.CRITICAL))
            return
        if abs(float(parameter.value) - expected) > 0.1:
            findings.append(self._finding("derived-mismatch", parameter_id, "Derived equation value is inconsistent.", DeviationSeverity.CRITICAL))

    def _finding(self, prefix: str, parameter_id: str, message: str, severity: DeviationSeverity) -> ValidationFinding:
        return ValidationFinding(
            f"{prefix}-{parameter_id}",
            ValidationCategory.CONFIGURATION,
            ValidationStatus.FAILED,
            severity,
            message,
            metadata={"parameter_id": parameter_id},
        )

    def _unit(self, name: str) -> str:
        if name.endswith("_hours") or name.endswith("_time_hours"):
            return "hours"
        if name.endswith("_kg"):
            return "kg"
        if name.endswith("_mm"):
            return "mm"
        if name.endswith("_ratio"):
            return "ratio"
        if "per_hour" in name or "capacity_items_per_hour" in name:
            return "per_hour"
        return "count"

    def _range(self, name: str) -> tuple[float | int, float | int] | None:
        if name.endswith("_ratio"):
            return (0, 1)
        if name.endswith("_hours"):
            return (0, 24)
        return (0, 1_000_000)
