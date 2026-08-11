"""Simulation result validation for impossible warehouse states."""

from __future__ import annotations

from typing import Mapping

from scientific_validation.models import DeviationSeverity, ValidationCategory, ValidationFinding, ValidationStatus


class SimulationValidationRuntime:
    """Validates completed simulation results without owning simulation execution."""

    def validate_result(self, result: object) -> tuple[ValidationFinding, ...]:
        findings: list[ValidationFinding] = []
        validation = self._mapping(getattr(result, "validation", {}))
        execution = self._mapping(getattr(result, "execution_report", {}))
        analytics = self._mapping(getattr(result, "analytics", {}))
        status = str(getattr(getattr(result, "status", ""), "value", getattr(result, "status", "")))
        if status not in {"completed", "validated"}:
            findings.append(self._finding("simulation-status", "Simulation result is not completed.", DeviationSeverity.CRITICAL))
        if validation.get("validation_status") not in {"passed", "validated", True}:
            findings.append(self._finding("simulation-validation", "Simulation validation status did not pass.", DeviationSeverity.CRITICAL))
        if execution and not execution.get("execution_completed", True):
            findings.append(self._finding("execution-completion", "Execution report is not completed.", DeviationSeverity.CRITICAL))
        timeline = getattr(result, "timeline_summary", None)
        if timeline is not None and getattr(timeline, "event_count", 0) <= 0:
            findings.append(self._finding("timeline-empty", "Timeline contains no events.", DeviationSeverity.CRITICAL))
        if execution:
            for key in ("events_executed", "entities_created", "batches_created", "entities_completed", "reservations_created", "queues_used"):
                if int(execution.get(key, 0)) < 0:
                    findings.append(self._finding(f"negative-{key}", f"{key} cannot be negative.", DeviationSeverity.CRITICAL))
        kpis = self._mapping(analytics.get("kpis", {}))
        for kpi_name, windows in kpis.items():
            for window_name, payload in self._mapping(windows).items():
                value = self._mapping(payload).get("value", 0.0)
                if isinstance(value, (int, float)) and value < 0 and "utilization" not in kpi_name:
                    findings.append(self._finding(f"negative-kpi-{kpi_name}-{window_name}", "KPI cannot be negative.", DeviationSeverity.CRITICAL))
        if not findings:
            findings.append(
                ValidationFinding(
                    "simulation-validation-passed",
                    ValidationCategory.SIMULATION,
                    ValidationStatus.VERIFIED,
                    DeviationSeverity.EXCELLENT,
                    "Simulation completion, timeline, conservation counters and KPI sign checks passed.",
                )
            )
        return tuple(findings)

    def _finding(self, finding_id: str, message: str, severity: DeviationSeverity) -> ValidationFinding:
        return ValidationFinding(finding_id, ValidationCategory.SIMULATION, ValidationStatus.FAILED, severity, message)

    def _mapping(self, value: object) -> Mapping[str, object]:
        return value if isinstance(value, Mapping) else {}
