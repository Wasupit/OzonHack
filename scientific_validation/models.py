"""Scientific validation contracts for engineering-grade model evidence."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Mapping


class ParameterSource(StrEnum):
    OFFICIAL_TASK = "official_task"
    ORGANIZER_ANSWER = "organizer_answer"
    DERIVED_EQUATION = "derived_equation"
    ENGINEERING_ESTIMATE = "engineering_estimate"
    VENDOR_DATASHEET = "vendor_datasheet"
    LITERATURE = "literature"
    FUTURE_MEASURED_VALUE = "future_measured_value"
    ASSUMPTION = "assumption"
    UNKNOWN = "unknown"


class ValidationStatus(StrEnum):
    NOT_VALIDATED = "not_validated"
    VERIFIED = "verified"
    WARNING = "warning"
    FAILED = "failed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class DeviationSeverity(StrEnum):
    EXCELLENT = "excellent"
    GOOD = "good"
    ACCEPTABLE = "acceptable"
    POOR = "poor"
    CRITICAL = "critical"


class ValidationCategory(StrEnum):
    OFFICIAL = "official_validation"
    ANALYTICAL = "analytical_validation"
    SIMULATION = "simulation_validation"
    CONFIGURATION = "configuration_validation"
    TIMELINE = "timeline_validation"
    WAREHOUSE = "warehouse_validation"
    OPTIMIZATION = "optimization_validation"
    ANALYTICS = "analytics_validation"


def _freeze(value: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return MappingProxyType(dict(value or {}))


@dataclass(frozen=True, slots=True)
class EngineeringEvidence:
    evidence_id: str
    source: ParameterSource
    evidence: str
    confidence: float
    validation_status: ValidationStatus
    origin: str
    reference: str
    engineering_note: str
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.evidence_id:
            raise ValueError("evidence_id is required")
        object.__setattr__(self, "metadata", _freeze(self.metadata))

    def to_dict(self) -> dict[str, object]:
        return {
            "evidence_id": self.evidence_id,
            "source": self.source.value,
            "evidence": self.evidence,
            "confidence": self.confidence,
            "validation_status": self.validation_status.value,
            "origin": self.origin,
            "reference": self.reference,
            "engineering_note": self.engineering_note,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class EngineeringParameter:
    parameter_id: str
    name: str
    symbol: str
    value: float | int | str | bool
    unit: str
    source: ParameterSource
    confidence: float
    validation_status: ValidationStatus
    official_flag: bool
    derived_flag: bool
    engineering_estimate: bool
    allowed_range: tuple[float | int, float | int] | None
    description: str
    evidence_id: str | None = None

    def __post_init__(self) -> None:
        if not self.parameter_id:
            raise ValueError("parameter_id is required")
        if not self.name:
            raise ValueError("parameter name is required")
        if not self.unit:
            raise ValueError("parameter unit is required")

    def to_dict(self) -> dict[str, object]:
        return {
            "parameter_id": self.parameter_id,
            "name": self.name,
            "symbol": self.symbol,
            "value": self.value,
            "unit": self.unit,
            "source": self.source.value,
            "confidence": self.confidence,
            "validation_status": self.validation_status.value,
            "official_flag": self.official_flag,
            "derived_flag": self.derived_flag,
            "engineering_estimate": self.engineering_estimate,
            "allowed_range": self.allowed_range,
            "description": self.description,
            "evidence_id": self.evidence_id,
        }


@dataclass(frozen=True, slots=True)
class Assumption:
    assumption_id: str
    description: str
    reason: str
    impact: str
    confidence: float
    validation_strategy: str
    future_improvement: str

    def to_dict(self) -> dict[str, object]:
        return {
            "assumption_id": self.assumption_id,
            "description": self.description,
            "reason": self.reason,
            "impact": self.impact,
            "confidence": self.confidence,
            "validation_strategy": self.validation_strategy,
            "future_improvement": self.future_improvement,
        }


@dataclass(frozen=True, slots=True)
class Tolerance:
    absolute: float = 0.0
    relative: float = 0.0
    percentage: float = 5.0

    def to_dict(self) -> dict[str, object]:
        return {"absolute": self.absolute, "relative": self.relative, "percentage": self.percentage}


@dataclass(frozen=True, slots=True)
class Deviation:
    expected: float
    observed: float
    absolute_difference: float
    relative_difference: float
    percentage_difference: float
    normalized_difference: float
    severity: DeviationSeverity
    impact: str
    explanation: str
    recommended_action: str

    def to_dict(self) -> dict[str, object]:
        return {
            "expected": self.expected,
            "observed": self.observed,
            "absolute_difference": self.absolute_difference,
            "relative_difference": self.relative_difference,
            "percentage_difference": self.percentage_difference,
            "normalized_difference": self.normalized_difference,
            "severity": self.severity.value,
            "impact": self.impact,
            "explanation": self.explanation,
            "recommended_action": self.recommended_action,
        }


@dataclass(frozen=True, slots=True)
class ValidationFinding:
    finding_id: str
    category: ValidationCategory
    status: ValidationStatus
    severity: DeviationSeverity
    message: str
    evidence_chain: tuple[str, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "evidence_chain", tuple(self.evidence_chain))
        object.__setattr__(self, "metadata", _freeze(self.metadata))

    def to_dict(self) -> dict[str, object]:
        return {
            "finding_id": self.finding_id,
            "category": self.category.value,
            "status": self.status.value,
            "severity": self.severity.value,
            "message": self.message,
            "evidence_chain": self.evidence_chain,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class CalibrationMatrixRow:
    parameter: str
    source: ParameterSource
    expected_value: float
    observed_value: float
    difference: float
    difference_percent: float
    confidence: float
    validation_status: ValidationStatus
    engineering_comment: str

    def to_dict(self) -> dict[str, object]:
        return {
            "parameter": self.parameter,
            "source": self.source.value,
            "expected_value": self.expected_value,
            "observed_value": self.observed_value,
            "difference": self.difference,
            "difference_percent": self.difference_percent,
            "confidence": self.confidence,
            "validation_status": self.validation_status.value,
            "engineering_comment": self.engineering_comment,
        }


@dataclass(frozen=True, slots=True)
class ConfidenceScore:
    category: str
    score: float
    explanation: str

    def to_dict(self) -> dict[str, object]:
        return {"category": self.category, "score": self.score, "explanation": self.explanation}


@dataclass(frozen=True, slots=True)
class BenchmarkResult:
    benchmark_id: str
    baseline_value: float
    comparison_value: float
    difference: float
    percentage_difference: float
    engineering_interpretation: str

    def to_dict(self) -> dict[str, object]:
        return {
            "benchmark_id": self.benchmark_id,
            "baseline_value": self.baseline_value,
            "comparison_value": self.comparison_value,
            "difference": self.difference,
            "percentage_difference": self.percentage_difference,
            "engineering_interpretation": self.engineering_interpretation,
        }


@dataclass(frozen=True, slots=True)
class CalibrationHistoryEntry:
    calibration_date: str
    simulation_version: str
    configuration_snapshot: Mapping[str, Any]
    validation_results: tuple[ValidationFinding, ...]
    confidence: float
    deviation_summary: Mapping[str, Any]

    def __post_init__(self) -> None:
        object.__setattr__(self, "configuration_snapshot", _freeze(self.configuration_snapshot))
        object.__setattr__(self, "validation_results", tuple(self.validation_results))
        object.__setattr__(self, "deviation_summary", _freeze(self.deviation_summary))

    def to_dict(self) -> dict[str, object]:
        return {
            "calibration_date": self.calibration_date,
            "simulation_version": self.simulation_version,
            "configuration_snapshot": dict(self.configuration_snapshot),
            "validation_results": tuple(finding.to_dict() for finding in self.validation_results),
            "confidence": self.confidence,
            "deviation_summary": dict(self.deviation_summary),
        }


@dataclass(frozen=True, slots=True)
class AcceptanceDecision:
    accepted: bool
    status: ValidationStatus
    confidence: float
    reasons: tuple[str, ...]
    critical_findings: tuple[ValidationFinding, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "reasons", tuple(self.reasons))
        object.__setattr__(self, "critical_findings", tuple(self.critical_findings))

    def to_dict(self) -> dict[str, object]:
        return {
            "accepted": self.accepted,
            "status": self.status.value,
            "confidence": self.confidence,
            "reasons": self.reasons,
            "critical_findings": tuple(finding.to_dict() for finding in self.critical_findings),
        }


@dataclass(frozen=True, slots=True)
class CalibrationReport:
    parameter_summary: Mapping[str, Any]
    official_parameters: tuple[Mapping[str, Any], ...]
    derived_parameters: tuple[Mapping[str, Any], ...]
    engineering_estimates: tuple[Mapping[str, Any], ...]
    assumptions: tuple[Mapping[str, Any], ...]
    calibration_results: tuple[Mapping[str, Any], ...]
    analytical_validation: tuple[Mapping[str, Any], ...]
    simulation_validation: tuple[Mapping[str, Any], ...]
    verification_results: tuple[Mapping[str, Any], ...]
    confidence_summary: tuple[Mapping[str, Any], ...]
    consistency_summary: tuple[Mapping[str, Any], ...]
    benchmark_summary: tuple[Mapping[str, Any], ...]
    warnings: tuple[str, ...]
    critical_findings: tuple[Mapping[str, Any], ...]
    future_calibration_opportunities: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "parameter_summary", _freeze(self.parameter_summary))
        for field_name in self.__dataclass_fields__:
            if field_name == "parameter_summary":
                continue
            object.__setattr__(self, field_name, tuple(getattr(self, field_name)))

    def to_dict(self) -> dict[str, object]:
        return {
            "parameter_summary": dict(self.parameter_summary),
            "official_parameters": self.official_parameters,
            "derived_parameters": self.derived_parameters,
            "engineering_estimates": self.engineering_estimates,
            "assumptions": self.assumptions,
            "calibration_results": self.calibration_results,
            "analytical_validation": self.analytical_validation,
            "simulation_validation": self.simulation_validation,
            "verification_results": self.verification_results,
            "confidence_summary": self.confidence_summary,
            "consistency_summary": self.consistency_summary,
            "benchmark_summary": self.benchmark_summary,
            "warnings": self.warnings,
            "critical_findings": self.critical_findings,
            "future_calibration_opportunities": self.future_calibration_opportunities,
        }
