"""Cross-layer consistency validation."""

from __future__ import annotations

from enum import Enum
from typing import Mapping

from scientific_validation.models import DeviationSeverity, ValidationCategory, ValidationFinding, ValidationStatus
from warehouse.configuration import WarehouseConfiguration


class ConsistencyRuntime:
    """Checks consistency across configuration, simulation, analytics, experiment and optimization layers."""

    def validate_layers(
        self,
        *,
        configuration: WarehouseConfiguration,
        simulation_report: Mapping[str, object],
        analytics: Mapping[str, object],
        experiment_result: object | None = None,
        optimization_result: object | None = None,
    ) -> tuple[ValidationFinding, ...]:
        findings: list[ValidationFinding] = []
        if (
            simulation_report.get("analytics")
            and analytics
            and self._canonical(simulation_report.get("analytics")) != self._canonical(analytics)
        ):
            findings.append(self._finding("analytics-report-mismatch", "Execution report analytics differ from result analytics."))
        if experiment_result is not None:
            snapshot = getattr(experiment_result, "configuration", {})
            for key in ("items_per_hour", "destination_count", "outbound_gate_count", "truck_cycle_hours"):
                if key in snapshot and snapshot[key] != getattr(configuration, key):
                    findings.append(self._finding(f"configuration-mismatch-{key}", f"{key} differs across layers."))
        if optimization_result is not None and not getattr(optimization_result, "candidate_results", ()):
            findings.append(self._finding("optimization-empty", "Optimization result has no candidate evidence."))
        if not findings:
            findings.append(
                ValidationFinding(
                    "consistency-validation-passed",
                    ValidationCategory.CONFIGURATION,
                    ValidationStatus.VERIFIED,
                    DeviationSeverity.EXCELLENT,
                    "Configuration, simulation, analytics, experiment and optimization views are consistent.",
                )
            )
        return tuple(findings)

    def _canonical(self, value: object) -> object:
        if isinstance(value, Enum):
            return value.value
        if isinstance(value, Mapping):
            return {str(key): self._canonical(item) for key, item in value.items()}
        if isinstance(value, (tuple, list, set)):
            return [self._canonical(item) for item in value]
        if hasattr(value, "to_dict") and callable(value.to_dict):
            return self._canonical(value.to_dict())
        return value

    def _finding(self, finding_id: str, message: str) -> ValidationFinding:
        return ValidationFinding(
            finding_id,
            ValidationCategory.CONFIGURATION,
            ValidationStatus.FAILED,
            DeviationSeverity.CRITICAL,
            message,
        )
