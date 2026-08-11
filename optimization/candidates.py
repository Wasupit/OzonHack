"""Candidate generation and validation runtimes."""

from __future__ import annotations

import random
import hashlib
from dataclasses import replace
from itertools import product
from typing import Any, Mapping

from experiments import ScenarioDefinition, SeedPolicy, SeedRuntime
from experiments.overrides import ParameterOverrideRuntime
from optimization.constraints import OFFICIAL_FIXED_DEFAULTS, OptimizationConstraintRuntime
from optimization.models import (
    Candidate,
    CandidateGenerationMethod,
    CandidateStatus,
    ConstraintStatus,
    DecisionVariable,
    DecisionVariableType,
    OptimizationProblemDefinition,
)


class CandidateRuntime:
    """Creates immutable candidates from decision values."""

    def __init__(self, overrides: ParameterOverrideRuntime | None = None) -> None:
        self.overrides = overrides or ParameterOverrideRuntime()

    def create(
        self,
        problem: OptimizationProblemDefinition,
        candidate_id: str,
        decision_values: Mapping[str, Any],
        *,
        seed: int,
        metadata: Mapping[str, Any] | None = None,
    ) -> Candidate:
        resolved = self._resolved_decisions(problem, decision_values)
        expanded = self.overrides.expand(resolved, validate=False)
        scenario = ScenarioDefinition(
            scenario_id=candidate_id,
            scenario_name=f"{problem.problem_name} {candidate_id}",
            description=f"Optimization candidate for {problem.problem_id}",
            parameter_overrides=expanded,
            group="Optimization",
            tags=("optimization_candidate",),
            metadata={"problem_id": problem.problem_id, **dict(metadata or {})},
        )
        return Candidate(
            candidate_id=candidate_id,
            problem_id=problem.problem_id,
            decision_values=resolved,
            configuration_overrides=expanded,
            scenario_definition=scenario,
            seed=seed,
            metadata=metadata or {},
        )

    def _resolved_decisions(
        self,
        problem: OptimizationProblemDefinition,
        decision_values: Mapping[str, Any],
    ) -> dict[str, Any]:
        resolved: dict[str, Any] = {}
        for variable in problem.decision_variables:
            if variable.name in decision_values:
                resolved[variable.name] = decision_values[variable.name]
            elif variable.default is not None:
                resolved[variable.name] = variable.default
        return resolved


class CandidateGeneratorRuntime:
    """Generates candidate configurations for registered search methods."""

    def __init__(self, candidate_runtime: CandidateRuntime | None = None) -> None:
        self.candidate_runtime = candidate_runtime or CandidateRuntime()
        self.seeds = SeedRuntime()

    def generate(
        self,
        problem: OptimizationProblemDefinition,
        *,
        recommendations: tuple[Mapping[str, Any], ...] = (),
    ) -> tuple[Candidate, ...]:
        policy = problem.candidate_generation_policy
        raw_values = self._raw_values(problem, recommendations=recommendations)
        if policy.include_baseline:
            raw_values = ({}, *raw_values)
        if policy.deduplicate:
            raw_values = self._deduplicate(raw_values)
        raw_values = raw_values[: policy.max_candidates]
        candidates: list[Candidate] = []
        for index, decision_values in enumerate(raw_values):
            candidate_id = f"{problem.problem_id}-candidate-{index:03d}"
            candidates.append(
                self.candidate_runtime.create(
                    problem,
                    candidate_id,
                    decision_values,
                    seed=self._seed(problem, candidate_id, index),
                    metadata={"generation_method": policy.method.value},
                )
            )
        return tuple(candidates)

    def _raw_values(
        self,
        problem: OptimizationProblemDefinition,
        *,
        recommendations: tuple[Mapping[str, Any], ...],
    ) -> tuple[Mapping[str, Any], ...]:
        method = problem.candidate_generation_policy.method
        if method == CandidateGenerationMethod.MANUAL:
            return problem.candidate_generation_policy.fixed_values
        if method in {CandidateGenerationMethod.GRID_SEARCH, CandidateGenerationMethod.EXPERIMENT_MATRIX, CandidateGenerationMethod.PARAMETER_SWEEP}:
            return self._grid_values(problem)
        if method in {CandidateGenerationMethod.RANDOM_SEARCH, CandidateGenerationMethod.BOUNDED_RANDOM_SEARCH}:
            return self._random_values(problem)
        if method == CandidateGenerationMethod.HEURISTIC:
            return self._heuristic_values(problem)
        if method == CandidateGenerationMethod.RECOMMENDATION_DERIVED:
            return self.from_recommendations(problem, recommendations)
        if method == CandidateGenerationMethod.SEQUENTIAL:
            return self._grid_values(problem)
        return ()

    def _grid_values(self, problem: OptimizationProblemDefinition) -> tuple[Mapping[str, Any], ...]:
        ranges = {
            variable.name: tuple(problem.candidate_generation_policy.parameter_ranges.get(variable.name, self._values_for_variable(variable)))
            for variable in problem.decision_variables
        }
        keys = tuple(ranges)
        combinations = product(*(ranges[key] for key in keys))
        return tuple(dict(zip(keys, values)) for values in combinations)

    def _random_values(self, problem: OptimizationProblemDefinition) -> tuple[Mapping[str, Any], ...]:
        rng = random.Random(problem.candidate_generation_policy.random_seed)
        values: list[Mapping[str, Any]] = []
        for _ in range(problem.candidate_generation_policy.max_candidates):
            candidate: dict[str, Any] = {}
            for variable in problem.decision_variables:
                candidate[variable.name] = self._sample_variable(variable, rng)
            values.append(candidate)
        return tuple(values)

    def _heuristic_values(self, problem: OptimizationProblemDefinition) -> tuple[Mapping[str, Any], ...]:
        values: list[Mapping[str, Any]] = []
        for variable in problem.decision_variables:
            if variable.upper_bound is not None:
                values.append({variable.name: variable.upper_bound})
            elif variable.allowed_values:
                values.append({variable.name: variable.allowed_values[-1]})
            elif variable.default is not None:
                values.append({variable.name: variable.default})
        return tuple(values)

    def from_recommendations(
        self,
        problem: OptimizationProblemDefinition,
        recommendations: tuple[Mapping[str, Any], ...],
    ) -> tuple[Mapping[str, Any], ...]:
        candidates: list[Mapping[str, Any]] = []
        variables = {variable.name: variable for variable in problem.decision_variables}
        for recommendation in recommendations:
            recommendation_type = str(recommendation.get("recommendation_type", ""))
            candidate = self._candidate_from_recommendation(recommendation_type, variables)
            if candidate:
                candidates.append(candidate)
        return tuple(candidates)

    def _candidate_from_recommendation(self, recommendation_type: str, variables: Mapping[str, DecisionVariable]) -> dict[str, Any]:
        mapping = {
            "increase_sorter_count": ("sorter_count", "increment"),
            "increase_operator_count": ("operator_count", "increment"),
            "increase_robot_count": ("robot_count", "increment"),
            "increase_gate_count": ("outbound_gate_count", "increment"),
            "increase_buffer": ("buffer_capacity", 1.20),
            "increase_queue_capacity": ("queue_capacity", 1.20),
            "increase_truck_frequency": ("truck_cycle_hours", 0.90),
            "increase_waste_capacity": ("waste_removal_count", "increment"),
            "increase_exception_capacity": ("exception_station_count", "increment"),
        }
        if recommendation_type not in mapping:
            return {}
        name, value = mapping[recommendation_type]
        if name not in variables:
            return {}
        baseline = variables[name].default
        if baseline is None:
            baseline = variables[name].lower_bound if variables[name].lower_bound is not None else 0
        if value == "increment":
            return {name: int(baseline) + 1}
        return {name: float(baseline) * float(value)}

    def _values_for_variable(self, variable: DecisionVariable) -> tuple[Any, ...]:
        if variable.allowed_values:
            return variable.allowed_values
        if variable.variable_type == DecisionVariableType.BOOLEAN:
            return (False, True)
        if variable.lower_bound is not None and variable.upper_bound is not None:
            step = variable.step or 1
            if variable.variable_type == DecisionVariableType.INTEGER:
                return tuple(range(int(variable.lower_bound), int(variable.upper_bound) + 1, int(step)))
            values: list[float] = []
            value = float(variable.lower_bound)
            while value <= float(variable.upper_bound) + 1e-12:
                values.append(round(value, 10))
                value += float(step)
            return tuple(values)
        if variable.default is not None:
            return (variable.default,)
        return ()

    def _sample_variable(self, variable: DecisionVariable, rng: random.Random) -> Any:
        values = self._values_for_variable(variable)
        if values:
            return values[rng.randrange(len(values))]
        if variable.variable_type == DecisionVariableType.FLOAT:
            return rng.uniform(float(variable.lower_bound or 0.0), float(variable.upper_bound or 1.0))
        if variable.variable_type == DecisionVariableType.INTEGER:
            return rng.randint(int(variable.lower_bound or 0), int(variable.upper_bound or 1))
        return variable.default

    def _deduplicate(self, raw_values: tuple[Mapping[str, Any], ...]) -> tuple[Mapping[str, Any], ...]:
        seen: set[tuple[tuple[str, Any], ...]] = set()
        deduped: list[Mapping[str, Any]] = []
        for values in raw_values:
            signature = tuple(sorted(values.items()))
            if signature in seen:
                continue
            seen.add(signature)
            deduped.append(values)
        return tuple(deduped)

    def _seed(self, problem: OptimizationProblemDefinition, candidate_id: str, index: int) -> int:
        if problem.seed_policy == SeedPolicy.FIXED:
            return problem.candidate_generation_policy.random_seed
        if problem.seed_policy == SeedPolicy.SEQUENTIAL:
            return problem.candidate_generation_policy.random_seed + index
        payload = f"{problem.problem_id}:{candidate_id}:{index}:{problem.candidate_generation_policy.random_seed}"
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        return int(digest[:12], 16) % 2_147_483_647


class CandidateValidationRuntime:
    """Validates candidates before simulation evaluation."""

    def __init__(
        self,
        constraints: OptimizationConstraintRuntime | None = None,
        overrides: ParameterOverrideRuntime | None = None,
    ) -> None:
        self.constraints = constraints or OptimizationConstraintRuntime()
        self.overrides = overrides or ParameterOverrideRuntime()

    def validate(self, problem: OptimizationProblemDefinition, candidate: Candidate) -> Candidate:
        variable_names = {variable.name for variable in problem.decision_variables}
        if "kty_reuse_ratio" in variable_names:
            variable_names.add("kty_damage_ratio")
        if "kty_damage_ratio" in variable_names:
            variable_names.add("kty_reuse_ratio")
        missing = [variable.name for variable in problem.decision_variables if variable.name not in candidate.decision_values]
        violations = list(self.constraints.official_fixed_violations(candidate.configuration_overrides, variable_names))
        try:
            self.overrides.validate(candidate.configuration_overrides)
        except Exception as exc:
            validation = {"status": ConstraintStatus.HARD_CONSTRAINT_VIOLATED.value, "errors": (str(exc),)}
            return replace(candidate, status=CandidateStatus.INVALID, validation=validation)
        configuration = self.overrides.apply(overrides=candidate.configuration_overrides)
        configuration_snapshot = self.overrides.snapshot(configuration)
        pre_values = {**configuration_snapshot, **candidate.decision_values}
        pre_problem_constraints = tuple(
            constraint for constraint in problem.constraints if constraint.parameter in pre_values
        )
        default_constraints = tuple(
            constraint
            for constraint in self.constraints.default_constraints()
            if not (constraint.parameter in OFFICIAL_FIXED_DEFAULTS and constraint.parameter in variable_names)
            and constraint.parameter not in {"simulation_completed", "validation_status", "active_reservations", "engineering_score"}
        )
        status, config_violations = self.constraints.evaluate_configuration(
            pre_values,
            pre_problem_constraints + default_constraints,
        )
        violations.extend(config_violations)
        if missing:
            validation = {"status": ConstraintStatus.HARD_CONSTRAINT_VIOLATED.value, "errors": (f"missing decision variables: {missing}",)}
            return replace(candidate, status=CandidateStatus.INVALID, validation=validation)
        if any(violation.severity.value == "hard" for violation in violations):
            validation = {
                "status": ConstraintStatus.HARD_CONSTRAINT_VIOLATED.value,
                "violations": tuple(violation.to_dict() for violation in violations),
            }
            return replace(candidate, status=CandidateStatus.INVALID, validation=validation)
        validation = {
            "status": status.value,
            "violations": tuple(violation.to_dict() for violation in violations),
            "deterministic": True,
        }
        return replace(candidate, status=CandidateStatus.VALIDATED, validation=validation)

    def deduplicate(self, candidates: tuple[Candidate, ...]) -> tuple[Candidate, ...]:
        seen: set[tuple[tuple[str, Any], ...]] = set()
        result: list[Candidate] = []
        for candidate in candidates:
            signature = tuple(sorted(candidate.configuration_overrides.items()))
            if signature in seen:
                continue
            seen.add(signature)
            result.append(candidate)
        return tuple(result)

    def _decision_defaults(self, problem: OptimizationProblemDefinition, candidate: Candidate) -> dict[str, Any]:
        values: dict[str, Any] = {}
        for variable in problem.decision_variables:
            if variable.name in candidate.decision_values:
                values[variable.name] = candidate.decision_values[variable.name]
            elif variable.default is not None:
                values[variable.name] = variable.default
        return values
