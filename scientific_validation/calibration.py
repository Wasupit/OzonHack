"""Calibration runtime comparing expected and observed engineering values."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Mapping

from scientific_validation.deviation import DeviationRuntime
from scientific_validation.models import (
    CalibrationHistoryEntry,
    CalibrationMatrixRow,
    EngineeringParameter,
    Tolerance,
    ValidationFinding,
    ValidationStatus,
)
from scientific_validation.tolerance import ToleranceRuntime


class CalibrationRuntime:
    """Builds calibration matrices and reproducible calibration history."""

    def __init__(self, deviation: DeviationRuntime | None = None, tolerances: ToleranceRuntime | None = None) -> None:
        self.tolerances = tolerances or ToleranceRuntime()
        self.deviation = deviation or DeviationRuntime(self.tolerances)

    def compare(
        self,
        parameter: EngineeringParameter,
        observed_value: float,
        *,
        tolerance: Tolerance | None = None,
    ) -> CalibrationMatrixRow:
        expected = float(parameter.value)
        deviation = self.deviation.compute(
            expected=expected,
            observed=float(observed_value),
            tolerance=tolerance,
            parameter=parameter.parameter_id,
        )
        status = ValidationStatus.VERIFIED if self.tolerances.within(deviation, tolerance) else ValidationStatus.WARNING
        return CalibrationMatrixRow(
            parameter=parameter.parameter_id,
            source=parameter.source,
            expected_value=expected,
            observed_value=float(observed_value),
            difference=deviation.absolute_difference,
            difference_percent=deviation.percentage_difference,
            confidence=parameter.confidence,
            validation_status=status,
            engineering_comment=deviation.explanation,
        )

    def calibration_matrix(
        self,
        parameters: tuple[EngineeringParameter, ...],
        observed_values: Mapping[str, float],
        *,
        tolerance: Tolerance | None = None,
    ) -> tuple[CalibrationMatrixRow, ...]:
        rows: list[CalibrationMatrixRow] = []
        for parameter in parameters:
            if isinstance(parameter.value, (int, float)) and parameter.parameter_id in observed_values:
                rows.append(self.compare(parameter, float(observed_values[parameter.parameter_id]), tolerance=tolerance))
        return tuple(rows)

    def history_entry(
        self,
        *,
        simulation_version: str,
        configuration_snapshot: Mapping[str, object],
        validation_results: tuple[ValidationFinding, ...],
        confidence: float,
        rows: tuple[CalibrationMatrixRow, ...],
    ) -> CalibrationHistoryEntry:
        poor = sum(1 for row in rows if row.validation_status != ValidationStatus.VERIFIED)
        return CalibrationHistoryEntry(
            calibration_date=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            simulation_version=simulation_version,
            configuration_snapshot=configuration_snapshot,
            validation_results=validation_results,
            confidence=confidence,
            deviation_summary={"row_count": len(rows), "warning_rows": poor},
        )
