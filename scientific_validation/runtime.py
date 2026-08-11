"""Top-level scientific validation runtime."""

from __future__ import annotations

from typing import Mapping

from scientific_validation.acceptance import AcceptanceRuntime
from scientific_validation.analytical import AnalyticalValidationRuntime
from scientific_validation.assumptions import AssumptionRuntime
from scientific_validation.benchmark import BenchmarkRuntime
from scientific_validation.calibration import CalibrationRuntime
from scientific_validation.confidence import ConfidenceRuntime
from scientific_validation.consistency import ConsistencyRuntime
from scientific_validation.cross_validation import CrossValidationRuntime
from scientific_validation.deviation import DeviationRuntime
from scientific_validation.evidence import EngineeringEvidenceRuntime
from scientific_validation.models import CalibrationReport, ValidationFinding, ValidationStatus
from scientific_validation.parameters import ParameterValidationRuntime
from scientific_validation.report import CalibrationReportRuntime
from scientific_validation.simulation import SimulationValidationRuntime
from scientific_validation.tolerance import ToleranceRuntime
from scientific_validation.traceability import EngineeringTraceabilityRuntime
from scientific_validation.verification import VerificationRuntime
from warehouse.configuration import WarehouseConfiguration


class ScientificValidationRuntime:
    """Owns scientific verification above simulation, domain, analytics, experiments and optimization."""

    def __init__(self) -> None:
        self.confidence = ConfidenceRuntime()
        self.tolerances = ToleranceRuntime()
        self.deviation = DeviationRuntime(self.tolerances)
        self.evidence = EngineeringEvidenceRuntime(self.confidence)
        self.parameters = ParameterValidationRuntime(self.confidence)
        self.assumptions = AssumptionRuntime()
        self.calibration = CalibrationRuntime(self.deviation, self.tolerances)
        self.analytical = AnalyticalValidationRuntime()
        self.simulation = SimulationValidationRuntime()
        self.benchmarks = BenchmarkRuntime()
        self.verification = VerificationRuntime()
        self.consistency = ConsistencyRuntime()
        self.cross_validation = CrossValidationRuntime()
        self.traceability = EngineeringTraceabilityRuntime()
        self.acceptance = AcceptanceRuntime()
        self.reports = CalibrationReportRuntime()

    def validate_experiment_result(
        self,
        result: object,
        *,
        configuration: WarehouseConfiguration | None = None,
    ) -> tuple[CalibrationReport, object]:
        config = configuration or self._configuration_from_result(result)
        parameters = self.parameters.default_parameters(config)
        assumptions = self.assumptions.defaults()
        parameter_findings = self.parameters.validate(parameters, config)
        assumption_findings = self.assumptions.validate(assumptions)
        analytical_findings = self.analytical.validate(config)
        simulation_findings = self.simulation.validate_result(result)
        verification_findings = self.verification.verify_result(result)
        observed = self._observed_values(result, config)
        calibration_rows = self.calibration.calibration_matrix(parameters, observed)
        consistency_findings = self.consistency.validate_layers(
            configuration=config,
            simulation_report=self._mapping(getattr(result, "execution_report", {})),
            analytics=self._mapping(getattr(result, "analytics", {})),
            experiment_result=result,
        )
        cross_findings = self.cross_validation.cross_check(
            analytical_rows=calibration_rows,
            simulation_findings=simulation_findings,
            analytics=getattr(result, "analytics", {}),
            experiment_result=result,
        )
        all_findings: tuple[ValidationFinding, ...] = (
            *parameter_findings,
            *assumption_findings,
            *analytical_findings,
            *simulation_findings,
            *verification_findings,
            *consistency_findings,
            *cross_findings,
        )
        parameter_score = self.confidence.score_parameters(parameters).score
        failed = any(finding.status == ValidationStatus.FAILED for finding in all_findings)
        calibration_passed = all(row.validation_status != ValidationStatus.FAILED for row in calibration_rows)
        confidence_scores = self.confidence.complete_confidence(
            configuration=95.0 if not failed else 50.0,
            analytical=95.0 if not any(finding.status == ValidationStatus.FAILED for finding in analytical_findings) else 40.0,
            simulation=95.0 if not any(finding.status == ValidationStatus.FAILED for finding in simulation_findings) else 40.0,
            calibration=90.0 if calibration_passed else 50.0,
            parameter=parameter_score,
        )
        overall = next(score.score for score in confidence_scores if score.category == "overall_engineering_confidence")
        replay_valid = bool(self._mapping(getattr(result, "validation", {})).get("replay_valid", True))
        simulation_completed = bool(self._mapping(getattr(result, "execution_report", {})).get("execution_completed", True))
        decision = self.acceptance.decide(
            simulation_completed=simulation_completed,
            replay_valid=replay_valid,
            validation_passed=not failed,
            calibration_passed=calibration_passed,
            engineering_confidence=overall,
            findings=all_findings,
        )
        benchmarks = self._benchmarks(result, config)
        report = self.reports.generate(
            parameters=parameters,
            assumptions=assumptions,
            calibration_rows=calibration_rows,
            analytical_findings=analytical_findings,
            simulation_findings=simulation_findings,
            verification_findings=(*parameter_findings, *assumption_findings, *verification_findings, *cross_findings),
            confidence_scores=confidence_scores,
            consistency_findings=consistency_findings,
            benchmarks=benchmarks,
            warnings=tuple(getattr(result, "warnings", ())),
        )
        return report, decision

    def _configuration_from_result(self, result: object) -> WarehouseConfiguration:
        payload = self._mapping(getattr(result, "configuration", {}))
        fields = set(WarehouseConfiguration.__dataclass_fields__)
        overrides = {key: value for key, value in payload.items() if key in fields and key != "scenario_overrides"}
        return WarehouseConfiguration.from_overrides(overrides) if overrides else WarehouseConfiguration.baseline()

    def _observed_values(self, result: object, configuration: WarehouseConfiguration) -> dict[str, float]:
        values = {
            "items_per_hour": float(configuration.items_per_hour),
            "items_per_kty": float(configuration.items_per_kty),
            "kty_per_pallet": float(configuration.kty_per_pallet),
            "destination_count": float(configuration.destination_count),
            "outbound_gate_count": float(configuration.outbound_gate_count),
            "kty_pallets_per_truck": float(configuration.kty_pallets_per_truck),
            "truck_cycle_hours": float(configuration.truck_cycle_hours),
            "kty_reuse_ratio": float(configuration.kty_reuse_ratio),
            "kty_damage_ratio": float(configuration.kty_damage_ratio),
            "kty_length_mm": float(configuration.kty_length_mm),
            "kty_width_mm": float(configuration.kty_width_mm),
            "kty_height_mm": float(configuration.kty_height_mm),
            "kty_max_weight_kg": float(configuration.kty_max_weight_kg),
            "item_max_weight_kg": float(configuration.item_max_weight_kg),
            "kty_per_hour": float(configuration.items_per_hour / configuration.items_per_kty),
            "pallets_per_hour": float((configuration.items_per_hour / configuration.items_per_kty) / configuration.kty_per_pallet),
            "outbound_capacity_items_per_hour": float(configuration.outbound_capacity_items_per_hour),
        }
        analytics = self._mapping(getattr(result, "analytics", {}))
        kpis = self._mapping(analytics.get("kpis", {}))
        for parameter_id, kpi_name in (
            ("items_per_hour", "items_per_hour"),
            ("kty_per_hour", "kty_per_hour"),
            ("pallets_per_hour", "pallets_per_hour"),
        ):
            measured = self._kpi(kpis, kpi_name)
            if measured > 0 and bool(self._mapping(getattr(result, "metadata", {})).get("full_scale_calibration", False)):
                values[parameter_id] = measured
        return values

    def _benchmarks(self, result: object, configuration: WarehouseConfiguration) -> tuple[object, ...]:
        kpis = self._mapping(self._mapping(getattr(result, "analytics", {})).get("kpis", {}))
        completed_items = self._kpi(kpis, "completed_items")
        return (
            self.benchmarks.compare("completed-items-vs-one-kty", float(configuration.items_per_kty), completed_items),
            self.benchmarks.compare("outbound-capacity-vs-target", configuration.items_per_hour, configuration.outbound_capacity_items_per_hour),
        )

    def _kpi(self, kpis: Mapping[str, object], name: str) -> float:
        windows = self._mapping(kpis.get(name, {}))
        entire = self._mapping(windows.get("entire_simulation", {}))
        value = entire.get("value", 0.0)
        return float(value) if isinstance(value, (int, float)) else 0.0

    def _mapping(self, value: object) -> Mapping[str, object]:
        return value if isinstance(value, Mapping) else {}
