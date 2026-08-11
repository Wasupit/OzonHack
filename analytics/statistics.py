"""Deterministic descriptive statistics for analytics runtimes."""

from __future__ import annotations

from collections import Counter
from math import sqrt
from statistics import mean, median

from analytics.models import DistributionSummary


class StatisticalRuntime:
    """Computes descriptive statistics only; no Monte Carlo or optimization."""

    def summarize(self, values: tuple[float, ...] | list[float]) -> DistributionSummary:
        clean = tuple(float(value) for value in values)
        if not clean:
            return DistributionSummary(
                count=0,
                minimum=0.0,
                maximum=0.0,
                mean=0.0,
                median=0.0,
                mode=None,
                variance=0.0,
                standard_deviation=0.0,
                p50=0.0,
                p90=0.0,
                p95=0.0,
                p99=0.0,
                peak=0.0,
                moving_average=0.0,
                rolling_average=0.0,
                histogram=(),
            )
        avg = mean(clean)
        variance = sum((value - avg) ** 2 for value in clean) / len(clean)
        return DistributionSummary(
            count=len(clean),
            minimum=min(clean),
            maximum=max(clean),
            mean=avg,
            median=median(clean),
            mode=self._mode(clean),
            variance=variance,
            standard_deviation=sqrt(variance),
            p50=self.percentile(clean, 50),
            p90=self.percentile(clean, 90),
            p95=self.percentile(clean, 95),
            p99=self.percentile(clean, 99),
            peak=max(clean),
            moving_average=self._tail_average(clean, 5),
            rolling_average=self._tail_average(clean, min(10, len(clean))),
            histogram=self.histogram(clean),
        )

    def percentile(self, values: tuple[float, ...] | list[float], percentile: float) -> float:
        clean = sorted(float(value) for value in values)
        if not clean:
            return 0.0
        if percentile <= 0:
            return clean[0]
        if percentile >= 100:
            return clean[-1]
        index = int(round((percentile / 100) * (len(clean) - 1)))
        return clean[index]

    def histogram(self, values: tuple[float, ...], *, buckets: int = 10) -> tuple[tuple[float, float, int], ...]:
        if not values:
            return ()
        minimum = min(values)
        maximum = max(values)
        if minimum == maximum:
            return ((minimum, maximum, len(values)),)
        width = (maximum - minimum) / buckets
        counts = [0 for _ in range(buckets)]
        for value in values:
            index = min(buckets - 1, int((value - minimum) / width))
            counts[index] += 1
        return tuple((minimum + index * width, minimum + (index + 1) * width, count) for index, count in enumerate(counts))

    def _mode(self, values: tuple[float, ...]) -> float | None:
        counts = Counter(values)
        value, count = counts.most_common(1)[0]
        if count <= 1:
            return None
        return value

    def _tail_average(self, values: tuple[float, ...], count: int) -> float:
        tail = values[-count:]
        return mean(tail) if tail else 0.0
