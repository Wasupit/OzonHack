"""Optimization report and diagnostics runtimes."""

from __future__ import annotations

from optimization.models import (
    CandidateEvaluationResult,
    OptimizationDiagnostics,
    OptimizationProblemDefinition,
    OptimizationReport,
    RankedCandidate,
)


class OptimizationResultRuntime:
    """Builds summaries and diagnostics for optimization results."""

    def diagnostics(
        self,
        generated_count: int,
        validated_count: int,
        results: tuple[CandidateEvaluationResult, ...],
    ) -> OptimizationDiagnostics:
        engineering_scores = tuple(result.engineering_score for result in results)
        durations = tuple(result.duration for result in results)
        throughput = tuple(result.experiment_result.kpi_value("items_per_hour") for result in results)
        cycle_time = tuple(result.experiment_result.kpi_value("cycle_time") for result in results)
        queue_wait = tuple(result.experiment_result.kpi_value("queue_waiting_time") for result in results)
        best_objective = max((result.objective_score for result in results), default=0.0)
        baseline_objective = results[0].objective_score if results else 0.0
        return OptimizationDiagnostics(
            candidates_generated=generated_count,
            candidates_validated=validated_count,
            candidates_executed=len(results),
            candidates_failed=sum(1 for result in results if result.status.value == "failed"),
            average_simulation_time=self._avg(durations),
            average_engineering_score=self._avg(engineering_scores),
            best_engineering_score=max(engineering_scores, default=0.0),
            worst_engineering_score=min(engineering_scores, default=0.0),
            objective_improvement=best_objective - baseline_objective,
            constraint_violations=sum(len(result.constraint_violations) for result in results),
            average_throughput=self._avg(throughput),
            average_cycle_time=self._avg(cycle_time),
            average_queue_wait=self._avg(queue_wait),
        )

    def summaries(
        self,
        problem: OptimizationProblemDefinition,
        results: tuple[CandidateEvaluationResult, ...],
        ranking: tuple[RankedCandidate, ...],
        diagnostics: OptimizationDiagnostics,
    ) -> dict[str, dict[str, object]]:
        best = ranking[0] if ranking else None
        return {
            "objective_summary": {
                "objective_count": len(problem.objectives),
                "best_objective_score": best.objective_score if best else 0.0,
                "objectives": tuple(objective.to_dict() for objective in problem.objectives),
            },
            "constraint_summary": {
                "constraint_count": len(problem.constraints),
                "violation_count": diagnostics.constraint_violations,
                "fixed_official_constraints": True,
            },
            "analytics_summary": {
                "candidate_count": len(results),
                "analytics_available": sum(1 for result in results if result.analytics),
            },
            "engineering_summary": {
                "best_engineering_score": diagnostics.best_engineering_score,
                "average_engineering_score": diagnostics.average_engineering_score,
            },
            "recommendation_summary": {
                "recommendation_count": sum(len(result.recommendations) for result in results),
            },
            "execution_summary": {
                "candidates_executed": diagnostics.candidates_executed,
                "candidates_failed": diagnostics.candidates_failed,
                "average_simulation_time": diagnostics.average_simulation_time,
            },
        }

    def _avg(self, values: tuple[float, ...]) -> float:
        return sum(values) / len(values) if values else 0.0


class OptimizationReportRuntime:
    """Generates machine-readable optimization reports."""

    def generate(
        self,
        problem: OptimizationProblemDefinition,
        results: tuple[CandidateEvaluationResult, ...],
        ranking: tuple[RankedCandidate, ...],
        diagnostics: OptimizationDiagnostics,
        summaries: dict[str, dict[str, object]],
    ) -> OptimizationReport:
        ranked_dicts = tuple(item.to_dict() for item in ranking)
        return OptimizationReport(
            optimization_summary={
                "problem_id": problem.problem_id,
                "problem_name": problem.problem_name,
                "status": "completed",
                "best_candidate": ranking[0].candidate_id if ranking else None,
            },
            problem_definition=problem.to_dict(),
            objective_summary=summaries["objective_summary"],
            constraint_summary=summaries["constraint_summary"],
            candidate_summary={
                "candidate_count": len(results),
                "candidate_ids": tuple(result.candidate_id for result in results),
            },
            top_ranked_candidates=ranked_dicts[:5],
            worst_candidates=tuple(reversed(ranked_dicts[-5:])),
            engineering_comparison=summaries["engineering_summary"],
            recommendation_summary=summaries["recommendation_summary"],
            execution_summary=summaries["execution_summary"],
            validation_summary={"optimization_validation": "pending_final_validation"},
            optimization_diagnostics=diagnostics.to_dict(),
            future_optimization_notes=(
                "OR-Tools integration is an extension point only.",
                "Genetic algorithms and Bayesian optimization are extension points only.",
                "Monte Carlo confidence intervals are not executed in P9.",
            ),
        )
