"""Experiment comparison runtime."""

from __future__ import annotations

from experiments.models import ExperimentComparison, ExperimentResult, ResultClassification


class ExperimentComparisonRuntime:
    """Compares baseline, scenarios, sweeps and replications deterministically."""

    LOWER_IS_BETTER = {
        "cycle_time",
        "lead_time",
        "queue_waiting_time",
        "resource_waiting_time",
        "blocking_time",
        "starvation_time",
    }

    DEFAULT_METRICS = (
        "items_per_hour",
        "cycle_time",
        "lead_time",
        "queue_waiting_time",
        "blocking_time",
        "starvation_time",
        "truck_fill_percent",
        "warehouse_throughput",
    )

    def compare(
        self,
        baseline: ExperimentResult,
        scenario: ExperimentResult,
        metrics: tuple[str, ...] | None = None,
    ) -> tuple[ExperimentComparison, ...]:
        selected = metrics or self.DEFAULT_METRICS
        return tuple(self._compare_metric(baseline, scenario, metric) for metric in selected)

    def compare_many(
        self,
        baseline: ExperimentResult,
        scenarios: tuple[ExperimentResult, ...],
        metrics: tuple[str, ...] | None = None,
    ) -> tuple[ExperimentComparison, ...]:
        comparisons: list[ExperimentComparison] = []
        for scenario in scenarios:
            comparisons.extend(self.compare(baseline, scenario, metrics))
        return tuple(comparisons)

    def _compare_metric(self, baseline: ExperimentResult, scenario: ExperimentResult, metric: str) -> ExperimentComparison:
        if baseline.status.value == "failed" or scenario.status.value == "failed":
            return ExperimentComparison(
                self._result_id(baseline),
                self._result_id(scenario),
                metric,
                0.0,
                0.0,
                0.0,
                0.0,
                0.0,
                ResultClassification.FAILED,
                "Comparison failed because one result failed.",
            )
        baseline_value = baseline.kpi_value(metric)
        scenario_value = scenario.kpi_value(metric)
        absolute = scenario_value - baseline_value
        relative = absolute / baseline_value if baseline_value else 0.0
        classification = self._classify(metric, absolute)
        return ExperimentComparison(
            self._result_id(baseline),
            self._result_id(scenario),
            metric,
            baseline_value,
            scenario_value,
            absolute,
            relative,
            relative * 100.0,
            classification,
            self._explain(metric, classification, absolute),
        )

    def _classify(self, metric: str, delta: float) -> ResultClassification:
        if abs(delta) < 1e-9:
            return ResultClassification.EQUIVALENT
        improved = delta < 0 if metric in self.LOWER_IS_BETTER else delta > 0
        return ResultClassification.IMPROVED if improved else ResultClassification.REGRESSED

    def _explain(self, metric: str, classification: ResultClassification, delta: float) -> str:
        if classification == ResultClassification.EQUIVALENT:
            return f"{metric} is equivalent within deterministic tolerance."
        return f"{metric} {classification.value} by {delta:.6f}."

    def _result_id(self, result: ExperimentResult) -> str:
        return f"{result.experiment_id}:{result.scenario_id}:{result.replication_index}"
