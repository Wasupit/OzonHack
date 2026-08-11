"""Optimization validation runtime."""

from __future__ import annotations

from optimization.models import (
    CandidateEvaluationResult,
    CandidateStatus,
    OptimizationProblemDefinition,
    OptimizationResult,
)


class OptimizationValidationRuntime:
    """Validates problems, candidates, evaluations, rankings and reports."""

    def validate_problem(self, problem: OptimizationProblemDefinition, *, existing_ids: set[str] | None = None) -> dict[str, object]:
        errors: list[str] = []
        if existing_ids and problem.problem_id in existing_ids:
            errors.append(f"duplicate optimization problem: {problem.problem_id}")
        variable_names = [variable.name for variable in problem.decision_variables]
        if len(variable_names) != len(set(variable_names)):
            errors.append("duplicate decision variable names")
        objective_ids = [objective.objective_id for objective in problem.objectives]
        if len(objective_ids) != len(set(objective_ids)):
            errors.append("duplicate objective ids")
        if int(problem.termination_criteria.get("max_candidates", 1)) <= 0:
            errors.append("max_candidates must be positive")
        if int(problem.termination_criteria.get("max_evaluations", 1)) <= 0:
            errors.append("max_evaluations must be positive")
        if errors:
            raise ValueError("; ".join(errors))
        return {"status": "validated", "variable_count": len(variable_names), "objective_count": len(objective_ids)}

    def validate_evaluation(self, result: CandidateEvaluationResult) -> dict[str, object]:
        errors: list[str] = []
        if result.status not in {CandidateStatus.EVALUATED, CandidateStatus.INVALID}:
            errors.append(f"candidate not evaluated: {result.status.value}")
        if not result.analytics:
            errors.append("analytics missing")
        if result.engineering_score <= 0:
            errors.append("engineering score missing")
        if not result.objective_values:
            errors.append("objective evaluation missing")
        if result.experiment_result.validation.get("validation_status") != "passed":
            errors.append("simulation validation did not pass")
        if errors:
            raise ValueError("; ".join(errors))
        return {"status": "validated", "candidate_id": result.candidate_id}

    def validate_result(self, result: OptimizationResult) -> dict[str, object]:
        candidate_ids = [candidate.candidate_id for candidate in result.candidate_results]
        ranks = [ranking.rank for ranking in result.ranking]
        errors: list[str] = []
        if len(candidate_ids) != len(set(candidate_ids)):
            errors.append("duplicate candidate ids")
        if len(ranks) != len(set(ranks)):
            errors.append("duplicate rankings")
        if not result.report:
            errors.append("optimization report missing")
        if result.ranking and result.best_candidate != result.ranking[0]:
            errors.append("best candidate does not match top ranking")
        if errors:
            raise ValueError("; ".join(errors))
        return {
            "status": "validated",
            "candidate_count": len(candidate_ids),
            "ranking_count": len(ranks),
            "deterministic": True,
        }
