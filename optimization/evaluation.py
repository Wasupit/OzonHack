"""Candidate evaluation through the experiment platform."""

from __future__ import annotations

from experiments import ExperimentDefinition, ExperimentPlatformRuntime, SeedPolicy
from optimization.constraints import OFFICIAL_FIXED_DEFAULTS, OptimizationConstraintRuntime
from optimization.models import (
    Candidate,
    CandidateEvaluationResult,
    CandidateStatus,
    ConstraintStatus,
    OptimizationProblemDefinition,
)
from optimization.objectives import ObjectiveRuntime


class CandidateEvaluationRuntime:
    """Evaluates candidates only through ExperimentPlatformRuntime."""

    def __init__(
        self,
        experiment_platform: ExperimentPlatformRuntime | None = None,
        objectives: ObjectiveRuntime | None = None,
        constraints: OptimizationConstraintRuntime | None = None,
    ) -> None:
        self.experiment_platform = experiment_platform or ExperimentPlatformRuntime()
        self.objectives = objectives or ObjectiveRuntime()
        self.constraints = constraints or OptimizationConstraintRuntime()

    def evaluate(self, problem: OptimizationProblemDefinition, candidate: Candidate) -> CandidateEvaluationResult:
        experiment_id = f"{problem.problem_id}-{candidate.candidate_id}"
        definition = ExperimentDefinition(
            experiment_id=experiment_id,
            experiment_name=f"Optimization {problem.problem_name} {candidate.candidate_id}",
            description=f"Candidate evaluation for {problem.problem_id}",
            baseline=candidate.scenario_definition,
            replication_count=1,
            seed_policy=SeedPolicy.FIXED,
            base_seed=candidate.seed,
            termination_criteria={
                "max_events": int(problem.evaluation_policy.get("max_events", 20000)),
                "inbound_pallets": int(problem.evaluation_policy.get("inbound_pallets", 1)),
            },
            tags=("optimization_evaluation",),
            metadata={"problem_id": problem.problem_id, "candidate_id": candidate.candidate_id},
        )
        self.experiment_platform.register_experiment(definition)
        result = self.experiment_platform.run_experiment(experiment_id)[0]
        objective_values, objective_score = self.objectives.evaluate(result, problem.objectives)
        variable_names = {variable.name for variable in problem.decision_variables}
        default_constraints = tuple(
            constraint
            for constraint in self.constraints.default_constraints()
            if not (constraint.parameter in OFFICIAL_FIXED_DEFAULTS and constraint.parameter in variable_names)
        )
        status, violations = self.constraints.evaluate_result(
            result,
            tuple(problem.constraints) + default_constraints,
            objective_values,
        )
        analytics = result.analytics
        recommendations = analytics.get("recommendations", ()) if isinstance(analytics, dict) else ()
        bottlenecks = analytics.get("bottlenecks", ()) if isinstance(analytics, dict) else ()
        candidate_status = CandidateStatus.EVALUATED if result.status.value == "completed" else CandidateStatus.FAILED
        if status == ConstraintStatus.HARD_CONSTRAINT_VIOLATED:
            candidate_status = CandidateStatus.INVALID
        return CandidateEvaluationResult(
            candidate_id=candidate.candidate_id,
            experiment_result=result,
            analytics=analytics,
            engineering_score=result.engineering_score,
            objective_values=objective_values,
            objective_score=objective_score,
            constraint_status=status,
            constraint_violations=violations,
            recommendations=tuple(recommendations),
            bottlenecks=tuple(bottlenecks),
            warnings=result.warnings,
            errors=() if candidate_status != CandidateStatus.FAILED else ("candidate simulation failed",),
            status=candidate_status,
            duration=result.duration,
            seed=candidate.seed,
        )
