"""Typed analytical objects for P7 engineering intelligence."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Mapping


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class BottleneckKind(StrEnum):
    CURRENT = "current"
    HISTORICAL = "historical"
    TRANSIENT = "transient"
    PERSISTENT = "persistent"
    POTENTIAL = "potential"


@dataclass(frozen=True, slots=True)
class DistributionSummary:
    count: int
    minimum: float
    maximum: float
    mean: float
    median: float
    mode: float | None
    variance: float
    standard_deviation: float
    p50: float
    p90: float
    p95: float
    p99: float
    peak: float
    moving_average: float
    rolling_average: float
    histogram: tuple[tuple[float, float, int], ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "count": self.count,
            "minimum": self.minimum,
            "maximum": self.maximum,
            "mean": self.mean,
            "median": self.median,
            "mode": self.mode,
            "variance": self.variance,
            "standard_deviation": self.standard_deviation,
            "p50": self.p50,
            "p90": self.p90,
            "p95": self.p95,
            "p99": self.p99,
            "peak": self.peak,
            "moving_average": self.moving_average,
            "rolling_average": self.rolling_average,
            "histogram": self.histogram,
        }


@dataclass(frozen=True, slots=True)
class KPIValue:
    name: str
    value: float
    unit: str
    source: str
    window: str
    summary: DistributionSummary

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "source": self.source,
            "window": self.window,
            "summary": self.summary.to_dict(),
        }


@dataclass(frozen=True, slots=True)
class EngineeringConstraint:
    constraint_id: str
    constraint_type: str
    source_id: str
    source_type: str
    severity: Severity
    impact: float
    confidence: float
    start_time: float
    end_time: float
    duration: float
    affected_processes: tuple[str, ...] = ()
    affected_resources: tuple[str, ...] = ()
    affected_kpi: tuple[str, ...] = ()
    evidence: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "affected_processes", tuple(self.affected_processes))
        object.__setattr__(self, "affected_resources", tuple(self.affected_resources))
        object.__setattr__(self, "affected_kpi", tuple(self.affected_kpi))
        object.__setattr__(self, "evidence", MappingProxyType(dict(self.evidence)))

    def to_dict(self) -> dict[str, object]:
        return {
            "constraint_id": self.constraint_id,
            "constraint_type": self.constraint_type,
            "source_id": self.source_id,
            "source_type": self.source_type,
            "severity": self.severity.value,
            "impact": self.impact,
            "confidence": self.confidence,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration": self.duration,
            "affected_processes": self.affected_processes,
            "affected_resources": self.affected_resources,
            "affected_kpi": self.affected_kpi,
            "evidence": dict(self.evidence),
        }


@dataclass(frozen=True, slots=True)
class Bottleneck:
    bottleneck_id: str
    kind: BottleneckKind
    source_id: str
    source_type: str
    rank: int
    impact_score: float
    confidence: float
    start_time: float
    peak_time: float
    recovery_time: float | None
    finish_time: float | None
    constraints: tuple[str, ...]
    affected_kpi: tuple[str, ...]
    explanation: str
    evidence: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "constraints", tuple(self.constraints))
        object.__setattr__(self, "affected_kpi", tuple(self.affected_kpi))
        object.__setattr__(self, "evidence", MappingProxyType(dict(self.evidence)))

    def to_dict(self) -> dict[str, object]:
        return {
            "bottleneck_id": self.bottleneck_id,
            "kind": self.kind.value,
            "source_id": self.source_id,
            "source_type": self.source_type,
            "rank": self.rank,
            "impact_score": self.impact_score,
            "confidence": self.confidence,
            "start_time": self.start_time,
            "peak_time": self.peak_time,
            "recovery_time": self.recovery_time,
            "finish_time": self.finish_time,
            "constraints": self.constraints,
            "affected_kpi": self.affected_kpi,
            "explanation": self.explanation,
            "evidence": dict(self.evidence),
        }


@dataclass(frozen=True, slots=True)
class RootCauseNode:
    node_id: str
    label: str
    node_type: str
    evidence: Mapping[str, Any] = field(default_factory=dict)
    children: tuple["RootCauseNode", ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "evidence", MappingProxyType(dict(self.evidence)))
        object.__setattr__(self, "children", tuple(self.children))

    def to_dict(self) -> dict[str, object]:
        return {
            "node_id": self.node_id,
            "label": self.label,
            "node_type": self.node_type,
            "evidence": dict(self.evidence),
            "children": tuple(child.to_dict() for child in self.children),
        }


@dataclass(frozen=True, slots=True)
class RootCauseAnalysis:
    bottleneck_id: str
    root: RootCauseNode
    propagation_depth: int
    affected_resources: tuple[str, ...]
    affected_operations: tuple[str, ...]
    affected_buffers: tuple[str, ...]
    affected_kpi: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "affected_resources", tuple(self.affected_resources))
        object.__setattr__(self, "affected_operations", tuple(self.affected_operations))
        object.__setattr__(self, "affected_buffers", tuple(self.affected_buffers))
        object.__setattr__(self, "affected_kpi", tuple(self.affected_kpi))

    def to_dict(self) -> dict[str, object]:
        return {
            "bottleneck_id": self.bottleneck_id,
            "root": self.root.to_dict(),
            "propagation_depth": self.propagation_depth,
            "affected_resources": self.affected_resources,
            "affected_operations": self.affected_operations,
            "affected_buffers": self.affected_buffers,
            "affected_kpi": self.affected_kpi,
        }


@dataclass(frozen=True, slots=True)
class Recommendation:
    recommendation_id: str
    recommendation_type: str
    action: str
    reason: str
    expected_benefit: str
    estimated_gain: float
    confidence: float
    impact: float
    difficulty: str
    affected_kpi: tuple[str, ...]
    supporting_bottleneck: str
    evidence_type: str = "heuristic_impact_proxy"

    def __post_init__(self) -> None:
        object.__setattr__(self, "affected_kpi", tuple(self.affected_kpi))

    def to_dict(self) -> dict[str, object]:
        return {
            "recommendation_id": self.recommendation_id,
            "recommendation_type": self.recommendation_type,
            "action": self.action,
            "reason": self.reason,
            "expected_benefit": self.expected_benefit,
            "estimated_gain": self.estimated_gain,
            "confidence": self.confidence,
            "impact": self.impact,
            "difficulty": self.difficulty,
            "affected_kpi": self.affected_kpi,
            "supporting_bottleneck": self.supporting_bottleneck,
            "evidence_type": self.evidence_type,
        }


@dataclass(frozen=True, slots=True)
class SensitivityResult:
    parameter: str
    baseline: float
    modified_value: float
    delta: float
    affected_kpi: str
    improvement: float
    regression: float
    sensitivity_score: float
    analysis_mode: str = "structural"

    def to_dict(self) -> dict[str, object]:
        return {
            "parameter": self.parameter,
            "baseline": self.baseline,
            "modified_value": self.modified_value,
            "delta": self.delta,
            "affected_kpi": self.affected_kpi,
            "improvement": self.improvement,
            "regression": self.regression,
            "sensitivity_score": self.sensitivity_score,
            "analysis_mode": self.analysis_mode,
        }


@dataclass(frozen=True, slots=True)
class ScenarioKPIDelta:
    kpi: str
    baseline: float
    scenario: float
    delta: float
    classification: str

    def to_dict(self) -> dict[str, object]:
        return {
            "kpi": self.kpi,
            "baseline": self.baseline,
            "scenario": self.scenario,
            "delta": self.delta,
            "classification": self.classification,
        }


@dataclass(frozen=True, slots=True)
class HeatmapDataset:
    heatmap_type: str
    unit: str
    cells: tuple[Mapping[str, Any], ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "cells", tuple(MappingProxyType(dict(cell)) for cell in self.cells))

    def to_dict(self) -> dict[str, object]:
        return {
            "heatmap_type": self.heatmap_type,
            "unit": self.unit,
            "cells": tuple(dict(cell) for cell in self.cells),
        }


@dataclass(frozen=True, slots=True)
class EngineeringScore:
    category: str
    score: float
    explanation: str
    evidence: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "evidence", MappingProxyType(dict(self.evidence)))

    def to_dict(self) -> dict[str, object]:
        return {
            "category": self.category,
            "score": self.score,
            "explanation": self.explanation,
            "evidence": dict(self.evidence),
        }


@dataclass(frozen=True, slots=True)
class AnalyticsReport:
    simulation_summary: Mapping[str, Any]
    operational_summary: Mapping[str, Any]
    resource_summary: Mapping[str, Any]
    queue_summary: Mapping[str, Any]
    buffer_summary: Mapping[str, Any]
    truck_summary: Mapping[str, Any]
    destination_summary: Mapping[str, Any]
    bottleneck_summary: Mapping[str, Any]
    constraint_summary: Mapping[str, Any]
    recommendation_summary: Mapping[str, Any]
    validation_summary: Mapping[str, Any]
    simulation_integrity: Mapping[str, Any]

    def __post_init__(self) -> None:
        for field_name in self.__dataclass_fields__:
            object.__setattr__(self, field_name, MappingProxyType(dict(getattr(self, field_name))))

    def to_dict(self) -> dict[str, object]:
        return {field_name: dict(getattr(self, field_name)) for field_name in self.__dataclass_fields__}


@dataclass(frozen=True, slots=True)
class EngineeringAnalyticsResult:
    kpis: Mapping[str, Mapping[str, Any]]
    constraints: tuple[EngineeringConstraint, ...]
    bottlenecks: tuple[Bottleneck, ...]
    root_causes: tuple[RootCauseAnalysis, ...]
    recommendations: tuple[Recommendation, ...]
    sensitivity: tuple[SensitivityResult, ...]
    scenario_comparison: tuple[ScenarioKPIDelta, ...]
    heatmaps: tuple[HeatmapDataset, ...]
    engineering_scores: tuple[EngineeringScore, ...]
    report: AnalyticsReport
    validation: Mapping[str, Any]

    def __post_init__(self) -> None:
        object.__setattr__(self, "kpis", MappingProxyType({key: dict(value) for key, value in self.kpis.items()}))
        object.__setattr__(self, "constraints", tuple(self.constraints))
        object.__setattr__(self, "bottlenecks", tuple(self.bottlenecks))
        object.__setattr__(self, "root_causes", tuple(self.root_causes))
        object.__setattr__(self, "recommendations", tuple(self.recommendations))
        object.__setattr__(self, "sensitivity", tuple(self.sensitivity))
        object.__setattr__(self, "scenario_comparison", tuple(self.scenario_comparison))
        object.__setattr__(self, "heatmaps", tuple(self.heatmaps))
        object.__setattr__(self, "engineering_scores", tuple(self.engineering_scores))
        object.__setattr__(self, "validation", MappingProxyType(dict(self.validation)))

    def to_dict(self) -> dict[str, object]:
        return {
            "kpis": {key: dict(value) for key, value in self.kpis.items()},
            "constraints": tuple(item.to_dict() for item in self.constraints),
            "bottlenecks": tuple(item.to_dict() for item in self.bottlenecks),
            "root_causes": tuple(item.to_dict() for item in self.root_causes),
            "recommendations": tuple(item.to_dict() for item in self.recommendations),
            "sensitivity": tuple(item.to_dict() for item in self.sensitivity),
            "scenario_comparison": tuple(item.to_dict() for item in self.scenario_comparison),
            "heatmaps": tuple(item.to_dict() for item in self.heatmaps),
            "engineering_scores": tuple(item.to_dict() for item in self.engineering_scores),
            "report": self.report.to_dict(),
            "validation": dict(self.validation),
        }
