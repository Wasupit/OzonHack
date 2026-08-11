"""P8 experiment platform contracts and result objects."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Mapping


class ExperimentStatus(StrEnum):
    CREATED = "created"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    VALIDATED = "validated"


class SeedPolicy(StrEnum):
    FIXED = "fixed"
    SEQUENTIAL = "sequential"
    HASH = "hash"
    EXPERIMENT = "experiment"
    FUTURE_MONTE_CARLO = "future_monte_carlo"


class SweepPolicy(StrEnum):
    FIXED_VALUES = "fixed_values"
    LINEAR_RANGE = "linear_range"
    INTEGER_RANGE = "integer_range"
    FLOATING_RANGE = "floating_range"
    PERCENTAGE_CHANGE = "percentage_change"
    MULTIPLIER = "multiplier"
    SCENARIO_SET = "scenario_set"


class ResultClassification(StrEnum):
    IMPROVED = "improved"
    EQUIVALENT = "equivalent"
    REGRESSED = "regressed"
    UNSUPPORTED = "unsupported"
    FAILED = "failed"


def _mapping(value: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return MappingProxyType(dict(value or {}))


@dataclass(frozen=True, slots=True)
class ScenarioDefinition:
    scenario_id: str
    scenario_name: str
    description: str = ""
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    group: str = "Baseline"
    tags: tuple[str, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.scenario_id:
            raise ValueError("scenario_id is required")
        if not self.scenario_name:
            raise ValueError("scenario_name is required")
        object.__setattr__(self, "parameter_overrides", _mapping(self.parameter_overrides))
        object.__setattr__(self, "tags", tuple(self.tags))
        object.__setattr__(self, "metadata", _mapping(self.metadata))

    def to_dict(self) -> dict[str, object]:
        return {
            "scenario_id": self.scenario_id,
            "scenario_name": self.scenario_name,
            "description": self.description,
            "parameter_overrides": dict(self.parameter_overrides),
            "group": self.group,
            "tags": self.tags,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class ExperimentDefinition:
    experiment_id: str
    experiment_name: str
    description: str
    baseline: ScenarioDefinition
    scenarios: tuple[ScenarioDefinition, ...] = ()
    parameter_overrides: Mapping[str, Any] = field(default_factory=dict)
    replication_count: int = 1
    seed_policy: SeedPolicy = SeedPolicy.FIXED
    base_seed: int = 20260707
    termination_criteria: Mapping[str, Any] = field(default_factory=lambda: {"max_events": 20000})
    comparison_rules: Mapping[str, Any] = field(default_factory=dict)
    tags: tuple[str, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.experiment_id:
            raise ValueError("experiment_id is required")
        if not self.experiment_name:
            raise ValueError("experiment_name is required")
        if self.replication_count <= 0:
            raise ValueError("replication_count must be positive")
        object.__setattr__(self, "scenarios", tuple(self.scenarios))
        object.__setattr__(self, "parameter_overrides", _mapping(self.parameter_overrides))
        object.__setattr__(self, "termination_criteria", _mapping(self.termination_criteria))
        object.__setattr__(self, "comparison_rules", _mapping(self.comparison_rules))
        object.__setattr__(self, "tags", tuple(self.tags))
        object.__setattr__(self, "metadata", _mapping(self.metadata))

    def all_scenarios(self) -> tuple[ScenarioDefinition, ...]:
        return (self.baseline, *self.scenarios)

    def to_dict(self) -> dict[str, object]:
        return {
            "experiment_id": self.experiment_id,
            "experiment_name": self.experiment_name,
            "description": self.description,
            "baseline": self.baseline.to_dict(),
            "scenarios": tuple(scenario.to_dict() for scenario in self.scenarios),
            "parameter_overrides": dict(self.parameter_overrides),
            "replication_count": self.replication_count,
            "seed_policy": self.seed_policy.value,
            "base_seed": self.base_seed,
            "termination_criteria": dict(self.termination_criteria),
            "comparison_rules": dict(self.comparison_rules),
            "tags": self.tags,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class SweepDefinition:
    parameter: str
    policy: SweepPolicy
    values: tuple[Any, ...] = ()
    start: float | None = None
    stop: float | None = None
    step: float | None = None
    multiplier: float | None = None
    percentage: float | None = None
    baseline_value: float | None = None
    group: str = "Parameter Sweep"

    def __post_init__(self) -> None:
        if not self.parameter:
            raise ValueError("sweep parameter is required")
        object.__setattr__(self, "values", tuple(self.values))


@dataclass(frozen=True, slots=True)
class ScenarioRunRequest:
    experiment_id: str
    scenario: ScenarioDefinition
    replication_index: int
    seed: int
    max_events: int = 20000
    inbound_pallets: int = 2


@dataclass(frozen=True, slots=True)
class TimelineSummary:
    event_count: int
    operation_count: int
    first_time: float
    last_time: float

    def to_dict(self) -> dict[str, object]:
        return {
            "event_count": self.event_count,
            "operation_count": self.operation_count,
            "first_time": self.first_time,
            "last_time": self.last_time,
        }


@dataclass(frozen=True, slots=True)
class ExperimentResult:
    experiment_id: str
    scenario_id: str
    scenario_name: str
    replication_index: int
    configuration: Mapping[str, Any]
    analytics: Mapping[str, Any]
    engineering_score: float
    warnings: tuple[str, ...]
    validation: Mapping[str, Any]
    execution_report: Mapping[str, Any]
    timeline_summary: TimelineSummary
    duration: float
    seed: int
    status: ExperimentStatus

    def __post_init__(self) -> None:
        object.__setattr__(self, "configuration", _mapping(self.configuration))
        object.__setattr__(self, "analytics", _mapping(self.analytics))
        object.__setattr__(self, "warnings", tuple(self.warnings))
        object.__setattr__(self, "validation", _mapping(self.validation))
        object.__setattr__(self, "execution_report", _mapping(self.execution_report))

    def kpi_value(self, kpi_name: str) -> float:
        kpis = self.analytics.get("kpis", {})
        if not isinstance(kpis, Mapping):
            return 0.0
        windows = kpis.get(kpi_name, {})
        if not isinstance(windows, Mapping):
            return 0.0
        entire = windows.get("entire_simulation", {})
        if not isinstance(entire, Mapping):
            return 0.0
        return float(entire.get("value", 0.0))

    def to_dict(self) -> dict[str, object]:
        return {
            "experiment_id": self.experiment_id,
            "scenario_id": self.scenario_id,
            "scenario_name": self.scenario_name,
            "replication_index": self.replication_index,
            "configuration": dict(self.configuration),
            "analytics": dict(self.analytics),
            "engineering_score": self.engineering_score,
            "warnings": self.warnings,
            "validation": dict(self.validation),
            "execution_report": dict(self.execution_report),
            "timeline_summary": self.timeline_summary.to_dict(),
            "duration": self.duration,
            "seed": self.seed,
            "status": self.status.value,
        }


@dataclass(frozen=True, slots=True)
class ExperimentComparison:
    baseline_result_id: str
    scenario_result_id: str
    metric: str
    baseline_value: float
    scenario_value: float
    absolute_difference: float
    relative_difference: float
    percentage_change: float
    classification: ResultClassification
    explanation: str

    def to_dict(self) -> dict[str, object]:
        return {
            "baseline_result_id": self.baseline_result_id,
            "scenario_result_id": self.scenario_result_id,
            "metric": self.metric,
            "baseline_value": self.baseline_value,
            "scenario_value": self.scenario_value,
            "absolute_difference": self.absolute_difference,
            "relative_difference": self.relative_difference,
            "percentage_change": self.percentage_change,
            "classification": self.classification.value,
            "explanation": self.explanation,
        }


@dataclass(frozen=True, slots=True)
class RankingCriterion:
    metric: str
    weight: float = 1.0
    higher_is_better: bool = True


@dataclass(frozen=True, slots=True)
class RankedExperimentResult:
    rank: int
    result_id: str
    scenario_id: str
    score: float
    criteria_scores: Mapping[str, float]
    status: ExperimentStatus

    def __post_init__(self) -> None:
        object.__setattr__(self, "criteria_scores", _mapping(self.criteria_scores))

    def to_dict(self) -> dict[str, object]:
        return {
            "rank": self.rank,
            "result_id": self.result_id,
            "scenario_id": self.scenario_id,
            "score": self.score,
            "criteria_scores": dict(self.criteria_scores),
            "status": self.status.value,
        }


@dataclass(frozen=True, slots=True)
class ExperimentReport:
    experiment_summary: Mapping[str, Any]
    scenario_summary: Mapping[str, Any]
    configuration_summary: Mapping[str, Any]
    execution_summary: Mapping[str, Any]
    analytics_summary: Mapping[str, Any]
    engineering_summary: Mapping[str, Any]
    constraint_summary: Mapping[str, Any]
    bottleneck_summary: Mapping[str, Any]
    recommendation_summary: Mapping[str, Any]
    validation_summary: Mapping[str, Any]
    ranking_summary: Mapping[str, Any]

    def __post_init__(self) -> None:
        for field_name in self.__dataclass_fields__:
            object.__setattr__(self, field_name, _mapping(getattr(self, field_name)))

    def to_dict(self) -> dict[str, object]:
        return {field_name: dict(getattr(self, field_name)) for field_name in self.__dataclass_fields__}
