"""Calibration report runtime."""

from __future__ import annotations

from scientific_validation.models import (
    Assumption,
    BenchmarkResult,
    CalibrationMatrixRow,
    CalibrationReport,
    ConfidenceScore,
    EngineeringParameter,
    ValidationFinding,
    ValidationStatus,
)


class CalibrationReportRuntime:
    """Generates machine-readable scientific calibration reports."""

    def generate(
        self,
        *,
        parameters: tuple[EngineeringParameter, ...],
        assumptions: tuple[Assumption, ...],
        calibration_rows: tuple[CalibrationMatrixRow, ...],
        analytical_findings: tuple[ValidationFinding, ...],
        simulation_findings: tuple[ValidationFinding, ...],
        verification_findings: tuple[ValidationFinding, ...],
        confidence_scores: tuple[ConfidenceScore, ...],
        consistency_findings: tuple[ValidationFinding, ...],
        benchmarks: tuple[BenchmarkResult, ...] = (),
        warnings: tuple[str, ...] = (),
    ) -> CalibrationReport:
        official = tuple(parameter.to_dict() for parameter in parameters if parameter.official_flag)
        derived = tuple(parameter.to_dict() for parameter in parameters if parameter.derived_flag)
        estimates = tuple(parameter.to_dict() for parameter in parameters if parameter.engineering_estimate)
        critical = tuple(
            finding.to_dict()
            for finding in (*analytical_findings, *simulation_findings, *verification_findings, *consistency_findings)
            if finding.status == ValidationStatus.FAILED
        )
        return CalibrationReport(
            parameter_summary={
                "total_parameters": len(parameters),
                "official_parameters": len(official),
                "derived_parameters": len(derived),
                "engineering_estimates": len(estimates),
                "calibration_rows": len(calibration_rows),
            },
            official_parameters=official,
            derived_parameters=derived,
            engineering_estimates=estimates,
            assumptions=tuple(assumption.to_dict() for assumption in assumptions),
            calibration_results=tuple(row.to_dict() for row in calibration_rows),
            analytical_validation=tuple(finding.to_dict() for finding in analytical_findings),
            simulation_validation=tuple(finding.to_dict() for finding in simulation_findings),
            verification_results=tuple(finding.to_dict() for finding in verification_findings),
            confidence_summary=tuple(score.to_dict() for score in confidence_scores),
            consistency_summary=tuple(finding.to_dict() for finding in consistency_findings),
            benchmark_summary=tuple(benchmark.to_dict() for benchmark in benchmarks),
            warnings=warnings,
            critical_findings=critical,
            future_calibration_opportunities=(
                "Replace engineering-estimate service times with measured station observations.",
                "Run full-load 100000 items/hour scenarios after large-scale performance tuning.",
                "Add vendor datasheet evidence for sorter, conveyor and box-forming rates.",
            ),
        )
