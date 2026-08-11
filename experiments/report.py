"""Experiment report runtime."""

from __future__ import annotations

from experiments.models import ExperimentDefinition, ExperimentReport, ExperimentResult, RankedExperimentResult


class ExperimentReportRuntime:
    """Generates machine-readable experiment reports."""

    def generate(
        self,
        definition: ExperimentDefinition,
        results: tuple[ExperimentResult, ...],
        rankings: tuple[RankedExperimentResult, ...],
    ) -> ExperimentReport:
        analytics_available = sum(1 for result in results if result.analytics)
        completed = sum(1 for result in results if result.status.value == "completed")
        best = rankings[0].to_dict() if rankings else None
        return ExperimentReport(
            experiment_summary={
                "experiment_id": definition.experiment_id,
                "experiment_name": definition.experiment_name,
                "scenario_count": len(definition.all_scenarios()),
                "replication_count": definition.replication_count,
                "result_count": len(results),
            },
            scenario_summary={
                "baseline": definition.baseline.to_dict(),
                "scenarios": tuple(scenario.to_dict() for scenario in definition.scenarios),
                "groups": tuple(sorted({scenario.group for scenario in definition.all_scenarios()})),
            },
            configuration_summary={
                "base_seed": definition.base_seed,
                "seed_policy": definition.seed_policy.value,
                "termination_criteria": dict(definition.termination_criteria),
                "parameter_overrides": dict(definition.parameter_overrides),
            },
            execution_summary={
                "completed_results": completed,
                "failed_results": len(results) - completed,
                "total_events": sum(int(result.execution_report.get("events_executed", 0)) for result in results),
                "total_operations": sum(result.timeline_summary.operation_count for result in results),
            },
            analytics_summary={
                "analytics_available": analytics_available,
                "average_engineering_score": self._average_score(results),
            },
            engineering_summary={
                "best": best,
                "rankings": tuple(ranking.to_dict() for ranking in rankings),
            },
            constraint_summary={
                "total_constraints": sum(len(result.analytics.get("constraints", ())) for result in results),
            },
            bottleneck_summary={
                "total_bottlenecks": sum(len(result.analytics.get("bottlenecks", ())) for result in results),
            },
            recommendation_summary={
                "total_recommendations": sum(len(result.analytics.get("recommendations", ())) for result in results),
            },
            validation_summary={
                "all_completed": completed == len(results),
                "all_have_analytics": analytics_available == len(results),
            },
            ranking_summary={"winner": best, "ranking_count": len(rankings)},
        )

    def _average_score(self, results: tuple[ExperimentResult, ...]) -> float:
        if not results:
            return 0.0
        return sum(result.engineering_score for result in results) / len(results)
