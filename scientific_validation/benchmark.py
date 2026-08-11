"""Benchmark runtime for comparing engineering values."""

from __future__ import annotations

from scientific_validation.models import BenchmarkResult


class BenchmarkRuntime:
    """Compares baseline, experiment, optimization and calibration values."""

    def compare(self, benchmark_id: str, baseline: float, comparison: float) -> BenchmarkResult:
        difference = comparison - baseline
        denominator = baseline if baseline != 0 else 1.0
        percentage = (difference / denominator) * 100.0
        if difference > 0:
            interpretation = "comparison is above baseline"
        elif difference < 0:
            interpretation = "comparison is below baseline"
        else:
            interpretation = "comparison equals baseline"
        return BenchmarkResult(
            benchmark_id=benchmark_id,
            baseline_value=baseline,
            comparison_value=comparison,
            difference=difference,
            percentage_difference=percentage,
            engineering_interpretation=interpretation,
        )
