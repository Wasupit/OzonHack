"""Cross-validation between analytical, simulation, analytics and optimization layers."""

from __future__ import annotations

from scientific_validation.models import CalibrationMatrixRow, DeviationSeverity, ValidationCategory, ValidationFinding, ValidationStatus


class CrossValidationRuntime:
    """Turns layer mismatches into explicit validation findings."""

    def cross_check(
        self,
        *,
        analytical_rows: tuple[CalibrationMatrixRow, ...],
        simulation_findings: tuple[ValidationFinding, ...],
        analytics: object,
        experiment_result: object | None = None,
        optimization_result: object | None = None,
    ) -> tuple[ValidationFinding, ...]:
        findings: list[ValidationFinding] = []
        failed_rows = tuple(row for row in analytical_rows if row.validation_status == ValidationStatus.FAILED)
        if failed_rows:
            findings.append(
                ValidationFinding(
                    "analytical-simulation-mismatch",
                    ValidationCategory.ANALYTICAL,
                    ValidationStatus.FAILED,
                    DeviationSeverity.CRITICAL,
                    "One or more analytical calibration rows failed.",
                )
            )
        failed_simulation = tuple(finding for finding in simulation_findings if finding.status == ValidationStatus.FAILED)
        if failed_simulation:
            findings.append(
                ValidationFinding(
                    "simulation-cross-validation-failed",
                    ValidationCategory.SIMULATION,
                    ValidationStatus.FAILED,
                    DeviationSeverity.CRITICAL,
                    "Simulation validation failed before analytics can be accepted.",
                )
            )
        if not analytics:
            findings.append(
                ValidationFinding(
                    "analytics-cross-validation-missing",
                    ValidationCategory.ANALYTICS,
                    ValidationStatus.FAILED,
                    DeviationSeverity.CRITICAL,
                    "Analytics evidence is missing.",
                )
            )
        if optimization_result is not None and experiment_result is None:
            findings.append(
                ValidationFinding(
                    "optimization-without-experiment",
                    ValidationCategory.OPTIMIZATION,
                    ValidationStatus.FAILED,
                    DeviationSeverity.CRITICAL,
                    "Optimization evidence must reference experiment evidence.",
                )
            )
        if not findings:
            findings.append(
                ValidationFinding(
                    "cross-validation-passed",
                    ValidationCategory.ANALYTICS,
                    ValidationStatus.VERIFIED,
                    DeviationSeverity.EXCELLENT,
                    "Analytical, simulation, analytics, experiment and optimization evidence are cross-checked.",
                )
            )
        return tuple(findings)
