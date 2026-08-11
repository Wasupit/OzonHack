"""P9 optimization contracts and immutable result objects."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Mapping

from experiments import ExperimentResult, ScenarioDefinition, SeedPolicy


class OptimizationStatus(StrEnum):
    CREATED = "created"
    VALIDATED = "validated"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DecisionVariableType(StrEnum):
    INTEGER = "integer"
    FLOAT = "float"
    CATEGORICAL = "categorical"
    BOOLEAN = "boolean"
    DISCRETE_SET = "discrete_set"
    RANGE = "range"
    PERCENTAGE_MULTIPLIER = "percentage_multiplier"


class ObjectiveDirection(StrEnum):
    MAXIMIZE = "maximize"
    MINIMIZE = "minimize"
    TARGET = "target"
    CONSTRAIN = "constrain"


class ObjectiveType(StrEnum):
    MAXIMIZE_ENGINEERING_SCORE = "maximize_engineering_score"
    MAXIMIZE_THROUGHPUT = "maximize_throughput"
    MAXIMIZE_ITEMS_COMPLETED = "maximize_items_completed"
    MAXIMIZE_TRUCKS_DEPARTED = "maximize_trucks_departed"
    MAXIMIZE_TRUCK_FILL = "maximize_truck_fill"
    MAXIMIZE_RESOURCE_BALANCE = "maximize_resource_balance"
    MAXIMIZE_AUTOMATION_SCORE = "maximize_automation_score"
    MINIMIZE_CYCLE_TIME = "minimize_cycle_time"
    MINIMIZE_LEAD_TIME = "minimize_lead_time"
    MINIMIZE_QUEUE_WAIT = "minimize_queue_wait"
    MINIMIZE_RESOURCE_WAIT = "minimize_resource_wait"
    MINIMIZE_BLOCKING_TIME = "minimize_blocking_time"
    MINIMIZE_STARVATION_TIME = "minimize_starvation_time"
    MINIMIZE_BUFFER_OVERFLOW = "minimize_buffer_overflow"
    MINIMIZE_REQUIRED_OPERATORS = "minimize_required_operators"
    MINIMIZE_RESOURCE_COUNT = "minimize_resource_count"
    MINIMIZE_FLOOR_AREA_PROXY = "minimize_floor_area_proxy"
    MINIMIZE_COST_PROXY = "minimize_cost_proxy"
    MINIMIZE_ENERGY_PROXY = "minimize_energy_proxy"
    TARGET_GATE_UTILIZATION = "target_gate_utilization"
    TARGET_SORTER_UTILIZATION = "target_sorter_utilization"
    TARGET_OPERATOR_UTILIZATION = "target_operator_utilization"


class OptimizationConstraintType(StrEnum):
    LOWER_BOUND = "lower_bound"
    UPPER_BOUND = "upper_bound"
    RANGE = "range"
    ALLOWED_VALUES = "allowed_values"
    FIXED_VALUE = "fixed_value"
    CAPACITY_LIMIT = "capacity_limit"
    BUDGET_PROXY = "budget_proxy"
    AREA_PROXY = "area_proxy"
    RESOURCE_LIMIT = "resource_limit"
    PERFORMANCE_MINIMUM = "performance_minimum"
    VALIDATION_REQUIRED = "validation_required"


class ConstraintSeverity(StrEnum):
    SOFT = "soft"
    HARD = "hard"


class ConstraintStatus(StrEnum):
    FEASIBLE = "feasible"
    INFEASIBLE = "infeasible"
    CONSTRAINT_VIOLATED = "constraint_violated"
    SOFT_CONSTRAINT_VIOLATED = "soft_constraint_violated"
    HARD_CONSTRAINT_VIOLATED = "hard_constraint_violated"


class CandidateStatus(StrEnum):
    CREATED = "created"
    VALIDATED = "validated"
    EVALUATED = "evaluated"
    INVALID = "invalid"
    FAILED = "failed"


class CandidateGenerationMethod(StrEnum):
    MANUAL = "manual"
    GRID_SEARCH = "grid_search"
    PARAMETER_SWEEP = "parameter_sweep"
    EXPERIMENT_MATRIX = "experiment_matrix"
    RANDOM_SEARCH = "random_search"
    BOUNDED_RANDOM_SEARCH = "bounded_random_search"
    HEURISTIC = "heuristic"
    RECOMMENDATION_DERIVED = "recommendation_derived"
    SEQUENTIAL = "sequential"


def _mapping(value: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return MappingProxyType(dict(value or {}))


@dataclass(frozen=True, slots=True)
class DecisionVariable:
    name: str
    variable_type: DecisionVariableType
    lower_bound: float | int | None = None
    upper_bound: float | int | None = None
    allowed_values: tuple[Any, ...] = ()
    step: float | int | None = None
    default: Any = None
    scenario_variable: bool = False
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("decision variable name is required")
        object.__setattr__(self, "allowed_values", tuple(self.allowed_values))
        object.__setattr__(self, "metadata", _mapping(self.metadata))

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "variable_type": self.variable_type.value,
            "lower_bound": self.lower_bound,
            "upper_bound": self.upper_bound,
            "allowed_values": self.allowed_values,
            "step": self.step,
            "default": self.default,
            "scenario_variable": self.scenario_variable,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class OptimizationObjective:
    objective_id: str
    objective_type: ObjectiveType
    direction: ObjectiveDirection
    weight: float = 1.0
    target_value: float | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.objective_id:
            raise ValueError("objective_id is required")
        if self.weight < 0:
            raise ValueError("objective weight cannot be negative")
        object.__setattr__(self, "metadata", _mapping(self.metadata))

    def to_dict(self) -> dict[str, object]:
        return {
            "objective_id": self.objective_id,
            "objective_type": self.objective_type.value,
            "direction": self.direction.value,
            "weight": self.weight,
            "target_value": self.target_value,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class OptimizationConstraint:
    constraint_id: str
    parameter: str
    constraint_type: OptimizationConstraintType
    severity: ConstraintSeverity = ConstraintSeverity.HARD
    lower_bound: float | None = None
    upper_bound: float | None = None
    value: Any = None
    allowed_values: tuple[Any, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.constraint_id:
            raise ValueError("constraint_id is required")
        if not self.parameter:
            raise ValueError("constraint parameter is required")
        object.__setattr__(self, "allowed_values", tuple(self.allowed_values))
        object.__setattr__(self, "metadata", _mapping(self.metadata))

    def to_dict(self) -> dict[str, object]:
        return {
            "constraint_id": self.constraint_id,
            "parameter": self.parameter,
            "constraint_type": self.constraint_type.value,
            "severity": self.severity.value,
            "lower_bound": self.lower_bound,
            "upper_bound": self.upper_bound,
            "value": self.value,
            "allowed_values": self.allowed_values,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class CandidateGenerationPolicy:
    method: CandidateGenerationMethod = CandidateGenerationMethod.GRID_SEARCH
    max_candidates: int = 10
    parameter_ranges: Mapping[str, tuple[Any, ...]] = field(default_factory=dict)
    fixed_values: tuple[Mapping[str, Any], ...] = ()
    step_sizes: Mapping[str, float] = field(default_factory=dict)
    random_seed: int = 20260707
    include_baseline: bool = True
    include_recommendation_candidates: bool = False
    deduplicate: bool = True
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.max_candidates <= 0:
            raise ValueError("max_candidates must be positive")
        object.__setattr__(self, "parameter_ranges", _mapping({key: tuple(value) for key, value in self.parameter_ranges.items()}))
        object.__setattr__(self, "fixed_values", tuple(MappingProxyType(dict(value)) for value in self.fixed_values))
        object.__setattr__(self, "step_sizes", _mapping(self.step_sizes))
        object.__setattr__(self, "metadata", _mapping(self.metadata))

    def to_dict(self) -> dict[str, object]:
        return {
            "method": self.method.value,
            "max_candidates": self.max_candidates,
            "parameter_ranges": {key: tuple(value) for key, value in self.parameter_ranges.items()},
            "fixed_values": tuple(dict(value) for value in self.fixed_values),
            "step_sizes": dict(self.step_sizes),
            "random_seed": self.random_seed,
            "include_baseline": self.include_baseline,
            "include_recommendation_candidates": self.include_recommendation_candidates,
            "deduplicate": self.deduplicate,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class OptimizationProblemDefinition:
    problem_id: str
    problem_name: str
    description: str
    baseline_scenario: ScenarioDefinition
    decision_variables: tuple[DecisionVariable, ...]
    objectives: tuple[OptimizationObjective, ...]
    constraints: tuple[OptimizationConstraint, ...] = ()
    candidate_generation_policy: CandidateGenerationPolicy = field(default_factory=CandidateGenerationPolicy)
    evaluation_policy: Mapping[str, Any] = field(default_factory=lambda: {"max_events": 20000, "inbound_pallets": 1})
    ranking_policy: Mapping[str, Any] = field(default_factory=dict)
    seed_policy: SeedPolicy = SeedPolicy.SEQUENTIAL
    experiment_template: Mapping[str, Any] = field(default_factory=dict)
    termination_criteria: Mapping[str, Any] = field(default_factory=lambda: {"max_candidates": 10, "max_evaluations": 10})
    metadata: Mapping[str, Any] = field(default_factory=dict)
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.problem_id:
            raise ValueError("problem_id is required")
        if not self.problem_name:
            raise ValueError("problem_name is required")
        if not self.decision_variables:
            raise ValueError("optimization problem requires decision variables")
        if not self.objectives:
            raise ValueError("optimization problem requires objectives")
        object.__setattr__(self, "decision_variables", tuple(self.decision_variables))
        object.__setattr__(self, "objectives", tuple(self.objectives))
        object.__setattr__(self, "constraints", tuple(self.constraints))
        object.__setattr__(self, "evaluation_policy", _mapping(self.evaluation_policy))
        object.__setattr__(self, "ranking_policy", _mapping(self.ranking_policy))
        object.__setattr__(self, "experiment_template", _mapping(self.experiment_template))
        object.__setattr__(self, "termination_criteria", _mapping(self.termination_criteria))
        object.__setattr__(self, "metadata", _mapping(self.metadata))
        object.__setattr__(self, "tags", tuple(self.tags))

    def to_dict(self) -> dict[str, object]:
        return {
            "problem_id": self.problem_id,
            "problem_name": self.problem_name,
            "description": self.description,
            "baseline_scenario": self.baseline_scenario.to_dict(),
            "decision_variables": tuple(variable.to_dict() for variable in self.decision_variables),
            "objectives": tuple(objective.to_dict() for objective in self.objectives),
            "constraints": tuple(constraint.to_dict() for constraint in self.constraints),
            "candidate_generation_policy": self.candidate_generation_policy.to_dict(),
            "evaluation_policy": dict(self.evaluation_policy),
            "ranking_policy": dict(self.ranking_policy),
            "seed_policy": self.seed_policy.value,
            "experiment_template": dict(self.experiment_template),
            "termination_criteria": dict(self.termination_criteria),
            "metadata": dict(self.metadata),
            "tags": self.tags,
        }


@dataclass(frozen=True, slots=True)
class Candidate:
    candidate_id: str
    problem_id: str
    decision_values: Mapping[str, Any]
    configuration_overrides: Mapping[str, Any]
    scenario_definition: ScenarioDefinition
    seed: int
    status: CandidateStatus = CandidateStatus.CREATED
    validation: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.candidate_id:
            raise ValueError("candidate_id is required")
        object.__setattr__(self, "decision_values", _mapping(self.decision_values))
        object.__setattr__(self, "configuration_overrides", _mapping(self.configuration_overrides))
        object.__setattr__(self, "validation", _mapping(self.validation))
        object.__setattr__(self, "metadata", _mapping(self.metadata))

    def to_dict(self) -> dict[str, object]:
        return {
            "candidate_id": self.candidate_id,
            "problem_id": self.problem_id,
            "decision_values": dict(self.decision_values),
            "configuration_overrides": dict(self.configuration_overrides),
            "scenario_definition": self.scenario_definition.to_dict(),
            "seed": self.seed,
            "status": self.status.value,
            "validation": dict(self.validation),
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class ConstraintViolation:
    constraint_id: str
    parameter: str
    actual_value: Any
    required_value: Any
    severity: ConstraintSeverity
    status: ConstraintStatus
    explanation: str

    def to_dict(self) -> dict[str, object]:
        return {
            "constraint_id": self.constraint_id,
            "parameter": self.parameter,
            "actual_value": self.actual_value,
            "required_value": self.required_value,
            "severity": self.severity.value,
            "status": self.status.value,
            "explanation": self.explanation,
        }


@dataclass(frozen=True, slots=True)
class CandidateEvaluationResult:
    candidate_id: str
    experiment_result: ExperimentResult
    analytics: Mapping[str, Any]
    engineering_score: float
    objective_values: Mapping[str, float]
    objective_score: float
    constraint_status: ConstraintStatus
    constraint_violations: tuple[ConstraintViolation, ...]
    recommendations: tuple[Mapping[str, Any], ...]
    bottlenecks: tuple[Mapping[str, Any], ...]
    warnings: tuple[str, ...]
    errors: tuple[str, ...]
    status: CandidateStatus
    duration: float
    seed: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "analytics", _mapping(self.analytics))
        object.__setattr__(self, "objective_values", _mapping(self.objective_values))
        object.__setattr__(self, "constraint_violations", tuple(self.constraint_violations))
        object.__setattr__(self, "recommendations", tuple(MappingProxyType(dict(item)) for item in self.recommendations))
        object.__setattr__(self, "bottlenecks", tuple(MappingProxyType(dict(item)) for item in self.bottlenecks))
        object.__setattr__(self, "warnings", tuple(self.warnings))
        object.__setattr__(self, "errors", tuple(self.errors))

    def to_dict(self) -> dict[str, object]:
        return {
            "candidate_id": self.candidate_id,
            "experiment_result": self.experiment_result.to_dict(),
            "analytics": dict(self.analytics),
            "engineering_score": self.engineering_score,
            "objective_values": dict(self.objective_values),
            "objective_score": self.objective_score,
            "constraint_status": self.constraint_status.value,
            "constraint_violations": tuple(violation.to_dict() for violation in self.constraint_violations),
            "recommendations": tuple(dict(item) for item in self.recommendations),
            "bottlenecks": tuple(dict(item) for item in self.bottlenecks),
            "warnings": self.warnings,
            "errors": self.errors,
            "status": self.status.value,
            "duration": self.duration,
            "seed": self.seed,
        }


@dataclass(frozen=True, slots=True)
class RankedCandidate:
    rank: int
    candidate_id: str
    score: float
    feasible: bool
    objective_score: float
    engineering_score: float
    explanation: str

    def to_dict(self) -> dict[str, object]:
        return {
            "rank": self.rank,
            "candidate_id": self.candidate_id,
            "score": self.score,
            "feasible": self.feasible,
            "objective_score": self.objective_score,
            "engineering_score": self.engineering_score,
            "explanation": self.explanation,
        }


@dataclass(frozen=True, slots=True)
class OptimizationDiagnostics:
    candidates_generated: int
    candidates_validated: int
    candidates_executed: int
    candidates_failed: int
    average_simulation_time: float
    average_engineering_score: float
    best_engineering_score: float
    worst_engineering_score: float
    objective_improvement: float
    constraint_violations: int
    average_throughput: float
    average_cycle_time: float
    average_queue_wait: float

    def to_dict(self) -> dict[str, object]:
        return {
            "candidates_generated": self.candidates_generated,
            "candidates_validated": self.candidates_validated,
            "candidates_executed": self.candidates_executed,
            "candidates_failed": self.candidates_failed,
            "average_simulation_time": self.average_simulation_time,
            "average_engineering_score": self.average_engineering_score,
            "best_engineering_score": self.best_engineering_score,
            "worst_engineering_score": self.worst_engineering_score,
            "objective_improvement": self.objective_improvement,
            "constraint_violations": self.constraint_violations,
            "average_throughput": self.average_throughput,
            "average_cycle_time": self.average_cycle_time,
            "average_queue_wait": self.average_queue_wait,
        }


@dataclass(frozen=True, slots=True)
class OptimizationReport:
    optimization_summary: Mapping[str, Any]
    problem_definition: Mapping[str, Any]
    objective_summary: Mapping[str, Any]
    constraint_summary: Mapping[str, Any]
    candidate_summary: Mapping[str, Any]
    top_ranked_candidates: tuple[Mapping[str, Any], ...]
    worst_candidates: tuple[Mapping[str, Any], ...]
    engineering_comparison: Mapping[str, Any]
    recommendation_summary: Mapping[str, Any]
    execution_summary: Mapping[str, Any]
    validation_summary: Mapping[str, Any]
    optimization_diagnostics: Mapping[str, Any]
    future_optimization_notes: tuple[str, ...]

    def __post_init__(self) -> None:
        for field_name in self.__dataclass_fields__:
            value = getattr(self, field_name)
            if isinstance(value, tuple):
                object.__setattr__(self, field_name, tuple(MappingProxyType(dict(item)) if isinstance(item, Mapping) else item for item in value))
            elif isinstance(value, Mapping):
                object.__setattr__(self, field_name, _mapping(value))

    def to_dict(self) -> dict[str, object]:
        result: dict[str, object] = {}
        for field_name in self.__dataclass_fields__:
            value = getattr(self, field_name)
            if isinstance(value, tuple):
                result[field_name] = tuple(dict(item) if isinstance(item, Mapping) else item for item in value)
            elif isinstance(value, Mapping):
                result[field_name] = dict(value)
            else:
                result[field_name] = value
        return result


@dataclass(frozen=True, slots=True)
class OptimizationResult:
    problem_id: str
    best_candidate: RankedCandidate | None
    ranking: tuple[RankedCandidate, ...]
    candidate_results: tuple[CandidateEvaluationResult, ...]
    objective_summary: Mapping[str, Any]
    constraint_summary: Mapping[str, Any]
    analytics_summary: Mapping[str, Any]
    engineering_summary: Mapping[str, Any]
    recommendation_summary: Mapping[str, Any]
    execution_summary: Mapping[str, Any]
    diagnostics: OptimizationDiagnostics
    report: OptimizationReport
    status: OptimizationStatus = OptimizationStatus.COMPLETED

    def __post_init__(self) -> None:
        object.__setattr__(self, "ranking", tuple(self.ranking))
        object.__setattr__(self, "candidate_results", tuple(self.candidate_results))
        object.__setattr__(self, "objective_summary", _mapping(self.objective_summary))
        object.__setattr__(self, "constraint_summary", _mapping(self.constraint_summary))
        object.__setattr__(self, "analytics_summary", _mapping(self.analytics_summary))
        object.__setattr__(self, "engineering_summary", _mapping(self.engineering_summary))
        object.__setattr__(self, "recommendation_summary", _mapping(self.recommendation_summary))
        object.__setattr__(self, "execution_summary", _mapping(self.execution_summary))

    def to_dict(self) -> dict[str, object]:
        return {
            "problem_id": self.problem_id,
            "best_candidate": self.best_candidate.to_dict() if self.best_candidate else None,
            "ranking": tuple(item.to_dict() for item in self.ranking),
            "candidate_results": tuple(item.to_dict() for item in self.candidate_results),
            "objective_summary": dict(self.objective_summary),
            "constraint_summary": dict(self.constraint_summary),
            "analytics_summary": dict(self.analytics_summary),
            "engineering_summary": dict(self.engineering_summary),
            "recommendation_summary": dict(self.recommendation_summary),
            "execution_summary": dict(self.execution_summary),
            "diagnostics": self.diagnostics.to_dict(),
            "report": self.report.to_dict(),
            "status": self.status.value,
        }


@dataclass(frozen=True, slots=True)
class OptimizationAlgorithmDescriptor:
    algorithm_id: str
    name: str
    method: CandidateGenerationMethod
    status: str
    description: str
    future_extension: bool = False

    def to_dict(self) -> dict[str, object]:
        return {
            "algorithm_id": self.algorithm_id,
            "name": self.name,
            "method": self.method.value,
            "status": self.status,
            "description": self.description,
            "future_extension": self.future_extension,
        }
