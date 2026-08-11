"""Configurable tolerance runtime for validation decisions."""

from __future__ import annotations

from scientific_validation.models import Deviation, DeviationSeverity, Tolerance


class ToleranceRuntime:
    """Classifies deviations using configurable engineering thresholds."""

    def __init__(
        self,
        *,
        excellent_percent: float = 1.0,
        good_percent: float = 3.0,
        acceptable_percent: float = 5.0,
        critical_percent: float = 15.0,
    ) -> None:
        self.excellent_percent = excellent_percent
        self.good_percent = good_percent
        self.acceptable_percent = acceptable_percent
        self.critical_percent = critical_percent

    def severity_for_percentage(self, percentage: float) -> DeviationSeverity:
        absolute = abs(percentage)
        if absolute < self.excellent_percent:
            return DeviationSeverity.EXCELLENT
        if absolute < self.good_percent:
            return DeviationSeverity.GOOD
        if absolute < self.acceptable_percent:
            return DeviationSeverity.ACCEPTABLE
        if absolute < self.critical_percent:
            return DeviationSeverity.POOR
        return DeviationSeverity.CRITICAL

    def within(self, deviation: Deviation, tolerance: Tolerance | None = None) -> bool:
        active = tolerance or Tolerance()
        return (
            abs(deviation.absolute_difference) <= active.absolute
            or abs(deviation.relative_difference) <= active.relative
            or abs(deviation.percentage_difference) <= active.percentage
        )
