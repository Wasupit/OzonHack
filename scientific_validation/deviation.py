"""Deviation calculations for calibration and benchmarking."""

from __future__ import annotations

from scientific_validation.models import Deviation, Tolerance
from scientific_validation.tolerance import ToleranceRuntime


class DeviationRuntime:
    """Computes absolute, relative, percentage and normalized deviations."""

    def __init__(self, tolerances: ToleranceRuntime | None = None) -> None:
        self.tolerances = tolerances or ToleranceRuntime()

    def compute(
        self,
        *,
        expected: float,
        observed: float,
        tolerance: Tolerance | None = None,
        parameter: str = "value",
    ) -> Deviation:
        difference = observed - expected
        denominator = expected if expected != 0 else 1.0
        relative = difference / denominator
        percentage = relative * 100.0
        normalized = abs(difference) / max(abs(expected), abs(observed), 1.0)
        severity = self.tolerances.severity_for_percentage(percentage)
        within = self.tolerances.within(
            Deviation(
                expected=expected,
                observed=observed,
                absolute_difference=difference,
                relative_difference=relative,
                percentage_difference=percentage,
                normalized_difference=normalized,
                severity=severity,
                impact="pending",
                explanation="pending",
                recommended_action="pending",
            ),
            tolerance,
        )
        return Deviation(
            expected=expected,
            observed=observed,
            absolute_difference=difference,
            relative_difference=relative,
            percentage_difference=percentage,
            normalized_difference=normalized,
            severity=severity,
            impact="within_tolerance" if within else "outside_tolerance",
            explanation=f"{parameter} observed={observed} expected={expected}.",
            recommended_action="accept" if within else "investigate calibration deviation",
        )
