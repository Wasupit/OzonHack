"""Sequential optimization search runtime."""

from __future__ import annotations

import time

from optimization.candidates import CandidateGeneratorRuntime, CandidateValidationRuntime
from optimization.evaluation import CandidateEvaluationRuntime
from optimization.models import CandidateEvaluationResult, CandidateStatus, OptimizationProblemDefinition, OptimizationResult, OptimizationStatus
from optimization.ranking import OptimizationRankingRuntime
from optimization.report import OptimizationReportRuntime, OptimizationResultRuntime
from optimization.validation import OptimizationValidationRuntime


class SearchRuntime:
    """Owns generation, validation, evaluation, ranking and stopping."""

    def __init__(
        self,
        *,
        generator: CandidateGeneratorRuntime | None = None,
        candidate_validation: CandidateValidationRuntime | None = None,
        evaluation: CandidateEvaluationRuntime | None = None,
        ranking: OptimizationRankingRuntime | None = None,
        result_runtime: OptimizationResultRuntime | None = None,
        reports: OptimizationReportRuntime | None = None,
        validation: OptimizationValidationRuntime | None = None,
    ) -> None:
        self.generator = generator or CandidateGeneratorRuntime()
        self.candidate_validation = candidate_validation or CandidateValidationRuntime()
        self.evaluation = evaluation or CandidateEvaluationRuntime()
        self.ranking = ranking or OptimizationRankingRuntime()
        self.result_runtime = result_runtime or OptimizationResultRuntime()
        self.reports = reports or OptimizationReportRuntime()
        self.validation = validation or OptimizationValidationRuntime()

    def run(
        self,
        problem: OptimizationProblemDefinition,
        *,
        recommendations: tuple[dict[str, object], ...] = (),
        manual_stop_flag: bool = False,
    ) -> OptimizationResult:
        self.validation.validate_problem(problem)
        generated = self.generator.generate(problem, recommendations=recommendations)
        generated = generated[: int(problem.termination_criteria.get("max_candidates", len(generated)))]
        generated = self.candidate_validation.deduplicate(generated)
        validated = tuple(self.candidate_validation.validate(problem, candidate) for candidate in generated)
        executable = tuple(candidate for candidate in validated if candidate.status == CandidateStatus.VALIDATED)
        max_evaluations = int(problem.termination_criteria.get("max_evaluations", len(executable)))
        max_failed = int(problem.termination_criteria.get("max_failed_candidates", max_evaluations))
        max_runtime = float(problem.termination_criteria.get("max_runtime_seconds", 1_000_000.0))
        target_score = float(problem.termination_criteria.get("target_score", 2.0))
        no_improvement_limit = int(problem.termination_criteria.get("no_improvement_limit", max_evaluations + 1))
        results: list[CandidateEvaluationResult] = []
        failed = 0
        no_improvement = 0
        best_score = -1.0
        started = time.monotonic()
        for candidate in executable:
            if manual_stop_flag:
                break
            if len(results) >= max_evaluations or failed >= max_failed:
                break
            if time.monotonic() - started > max_runtime:
                break
            result = self.evaluation.evaluate(problem, candidate)
            try:
                self.validation.validate_evaluation(result)
            except ValueError:
                failed += 1
            results.append(result)
            if result.objective_score > best_score:
                best_score = result.objective_score
                no_improvement = 0
            else:
                no_improvement += 1
            if best_score >= target_score or no_improvement >= no_improvement_limit:
                break
        result_tuple = tuple(results)
        ranking = self.ranking.rank(result_tuple)
        diagnostics = self.result_runtime.diagnostics(len(generated), len(executable), result_tuple)
        summaries = self.result_runtime.summaries(problem, result_tuple, ranking, diagnostics)
        report = self.reports.generate(problem, result_tuple, ranking, diagnostics, summaries)
        optimization_result = OptimizationResult(
            problem_id=problem.problem_id,
            best_candidate=ranking[0] if ranking else None,
            ranking=ranking,
            candidate_results=result_tuple,
            objective_summary=summaries["objective_summary"],
            constraint_summary=summaries["constraint_summary"],
            analytics_summary=summaries["analytics_summary"],
            engineering_summary=summaries["engineering_summary"],
            recommendation_summary=summaries["recommendation_summary"],
            execution_summary=summaries["execution_summary"],
            diagnostics=diagnostics,
            report=report,
            status=OptimizationStatus.COMPLETED,
        )
        self.validation.validate_result(optimization_result)
        return optimization_result
