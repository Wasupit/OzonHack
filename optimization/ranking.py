"""Optimization candidate ranking runtime."""

from __future__ import annotations

from optimization.models import CandidateEvaluationResult, CandidateStatus, ConstraintStatus, RankedCandidate


class OptimizationRankingRuntime:
    """Ranks candidates deterministically by objective, feasibility and engineering quality."""

    def rank(self, results: tuple[CandidateEvaluationResult, ...]) -> tuple[RankedCandidate, ...]:
        scored = [(result, self._score(result)) for result in results]
        scored.sort(key=lambda item: (-item[1], item[0].candidate_id))
        return tuple(
            RankedCandidate(
                rank=index,
                candidate_id=result.candidate_id,
                score=score,
                feasible=self._feasible(result),
                objective_score=result.objective_score,
                engineering_score=result.engineering_score,
                explanation=self._explain(result, score),
            )
            for index, (result, score) in enumerate(scored, start=1)
        )

    def _score(self, result: CandidateEvaluationResult) -> float:
        feasibility_bonus = 1.0 if self._feasible(result) else 0.0
        completion_bonus = 1.0 if result.status == CandidateStatus.EVALUATED else 0.0
        validation_bonus = 1.0 if result.experiment_result.validation.get("validation_status") == "passed" else 0.0
        recommendation_penalty = min(0.10, len(result.recommendations) * 0.005)
        violation_penalty = min(0.50, len(result.constraint_violations) * 0.10)
        return (
            result.objective_score * 0.50
            + result.engineering_score / 100.0 * 0.25
            + feasibility_bonus * 0.10
            + completion_bonus * 0.10
            + validation_bonus * 0.05
            - recommendation_penalty
            - violation_penalty
        )

    def _feasible(self, result: CandidateEvaluationResult) -> bool:
        return result.constraint_status in {ConstraintStatus.FEASIBLE, ConstraintStatus.SOFT_CONSTRAINT_VIOLATED}

    def _explain(self, result: CandidateEvaluationResult, score: float) -> str:
        if not self._feasible(result):
            return f"Candidate {result.candidate_id} is infeasible with score {score:.4f}."
        return f"Candidate {result.candidate_id} ranked by objective score {result.objective_score:.4f} and engineering score {result.engineering_score:.2f}."
