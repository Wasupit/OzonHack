"""Focused P10 scientific validation runtime tests."""

from __future__ import annotations

import unittest

from experiments import ExperimentResult, ExperimentStatus
from experiments.models import TimelineSummary
from scientific_validation import (
    AcceptanceRuntime,
    AnalyticalValidationRuntime,
    AssumptionRuntime,
    CalibrationRuntime,
    ConfidenceRuntime,
    CrossValidationRuntime,
    DeviationRuntime,
    DeviationSeverity,
    EngineeringEvidenceRuntime,
    EngineeringTraceabilityRuntime,
    ParameterSource,
    ParameterValidationRuntime,
    ScientificValidationRuntime,
    SimulationValidationRuntime,
    Tolerance,
    ToleranceRuntime,
    ValidationStatus,
)
from warehouse.configuration import WarehouseConfiguration


def baseline_configuration_payload() -> dict[str, object]:
    config = WarehouseConfiguration.baseline()
    return {name: getattr(config, name) for name in WarehouseConfiguration.__dataclass_fields__}


def kpi(value: float, unit: str = "count") -> dict[str, object]:
    return {
        "entire_simulation": {
            "name": "synthetic",
            "value": value,
            "unit": unit,
            "source": "test",
            "window": "entire_simulation",
            "summary": {"count": 1, "mean": value},
        }
    }


def completed_result() -> ExperimentResult:
    return ExperimentResult(
        experiment_id="p10",
        scenario_id="baseline",
        scenario_name="Baseline",
        replication_index=0,
        configuration=baseline_configuration_payload(),
        analytics={
            "kpis": {
                "items_per_hour": kpi(100000.0, "items/hour"),
                "kty_per_hour": kpi(3703.7, "kty/hour"),
                "pallets_per_hour": kpi(185.2, "pallets/hour"),
                "completed_items": kpi(1080.0, "items"),
            },
            "engineering_scores": ({"category": "capacity", "score": 90.0},),
            "validation": {"status": "passed", "deterministic": True},
        },
        engineering_score=90.0,
        warnings=(),
        validation={"validation_status": "passed", "replay_valid": True},
        execution_report={
            "execution_completed": True,
            "events_executed": 100,
            "entities_created": 20,
            "batches_created": 2,
            "entities_completed": 20,
            "reservations_created": 0,
            "queues_used": 8,
            "validation_status": "passed",
        },
        timeline_summary=TimelineSummary(event_count=100, operation_count=40, first_time=0.0, last_time=1.0),
        duration=1.0,
        seed=20260707,
        status=ExperimentStatus.COMPLETED,
    )


class ScientificValidationRuntimeTests(unittest.TestCase):
    def test_parameter_source_tracking_and_confidence(self) -> None:
        runtime = ParameterValidationRuntime()
        parameters = runtime.default_parameters()
        confidence = ConfidenceRuntime()

        self.assertTrue(all(parameter.source != ParameterSource.UNKNOWN for parameter in parameters))
        self.assertEqual(confidence.confidence_for_source(ParameterSource.OFFICIAL_TASK), 100.0)
        self.assertGreater(confidence.score_parameters(parameters).score, 80.0)
        self.assertEqual(runtime.validate(parameters)[0].status, ValidationStatus.VERIFIED)

    def test_evidence_runtime_preserves_chain(self) -> None:
        evidence = EngineeringEvidenceRuntime()
        evidence.create(
            "truck-cycle",
            source=ParameterSource.ORGANIZER_ANSWER,
            evidence="Truck cycle is 2 hours.",
            origin="Information.txt",
            reference="Organizer clarification",
            engineering_note="Outbound gate feasibility uses this value.",
        )

        self.assertEqual(evidence.get("truck-cycle").confidence, 95.0)
        self.assertEqual(evidence.chain("truck-cycle"), ("truck-cycle",))

    def test_assumption_validation_requires_complete_fields(self) -> None:
        assumptions = AssumptionRuntime()

        self.assertEqual(assumptions.validate(assumptions.defaults())[0].status, ValidationStatus.VERIFIED)

    def test_deviation_and_tolerance_handling(self) -> None:
        tolerance = Tolerance(percentage=5.0)
        deviation = DeviationRuntime(ToleranceRuntime()).compute(expected=100.0, observed=102.5, tolerance=tolerance)

        self.assertEqual(deviation.severity, DeviationSeverity.GOOD)
        self.assertEqual(deviation.impact, "within_tolerance")

    def test_calibration_matrix_generation(self) -> None:
        parameters = ParameterValidationRuntime().default_parameters()
        row = CalibrationRuntime().calibration_matrix(parameters, {"items_per_hour": 100000.0})[0]

        self.assertEqual(row.parameter, "items_per_hour")
        self.assertEqual(row.validation_status, ValidationStatus.VERIFIED)

    def test_analytical_equations_validate_baseline(self) -> None:
        findings = AnalyticalValidationRuntime().validate(WarehouseConfiguration.baseline())

        self.assertEqual(findings[0].status, ValidationStatus.VERIFIED)

    def test_simulation_validation_rejects_missing_completion(self) -> None:
        result = completed_result()
        failed = ExperimentResult(
            **{**result.to_dict(), "status": ExperimentStatus.FAILED, "timeline_summary": result.timeline_summary}
        )

        findings = SimulationValidationRuntime().validate_result(failed)

        self.assertTrue(any(finding.status == ValidationStatus.FAILED for finding in findings))

    def test_cross_validation_and_acceptance_logic(self) -> None:
        cross = CrossValidationRuntime().cross_check(
            analytical_rows=(),
            simulation_findings=(),
            analytics={"kpis": {}},
            experiment_result=completed_result(),
        )
        decision = AcceptanceRuntime().decide(
            simulation_completed=True,
            replay_valid=True,
            validation_passed=True,
            calibration_passed=True,
            engineering_confidence=90.0,
            findings=(),
        )

        self.assertEqual(cross[0].status, ValidationStatus.VERIFIED)
        self.assertTrue(decision.accepted)

    def test_traceability_chain(self) -> None:
        traceability = EngineeringTraceabilityRuntime()
        chain = traceability.trace_recommendation(
            recommendation="increase buffer",
            root_cause="outbound saturation",
            constraint="buffer capacity",
            kpi="queue wait",
            simulation_event="pallet queued",
            configuration="outbound_buffer_capacity",
            official_requirement="24 gates",
        )

        self.assertEqual(traceability.validate_chain(chain).status, ValidationStatus.VERIFIED)

    def test_scientific_runtime_generates_report_and_acceptance(self) -> None:
        report, decision = ScientificValidationRuntime().validate_experiment_result(completed_result())
        data = report.to_dict()

        self.assertTrue(decision.accepted)
        self.assertGreater(data["parameter_summary"]["total_parameters"], 0)
        self.assertGreater(len(data["calibration_results"]), 0)
        self.assertGreater(len(data["confidence_summary"]), 0)
        self.assertEqual(len(data["critical_findings"]), 0)


if __name__ == "__main__":
    unittest.main()
