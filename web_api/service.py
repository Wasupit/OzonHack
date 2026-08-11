"""Web demo orchestration service built on existing public runtimes."""

from __future__ import annotations

import csv
import io
import json
from typing import Any, Mapping

from experiments import (
    ExperimentDefinition,
    ExperimentPlatformRuntime,
    ExperimentResult,
    ExperimentStatus,
    ScenarioDefinition,
    SeedPolicy,
    SweepDefinition,
    SweepPolicy,
)
from experiments.models import TimelineSummary
from integration.bootstrap import SimulationBootstrap
from optimization import (
    CandidateGenerationMethod,
    CandidateGenerationPolicy,
    DecisionVariable,
    DecisionVariableType,
    ObjectiveDirection,
    ObjectiveType,
    OptimizationConstraint,
    OptimizationConstraintType,
    OptimizationObjective,
    OptimizationProblemDefinition,
    OptimizationRuntime,
)
from scientific_validation import ScientificValidationRuntime
from warehouse.configuration import WarehouseConfiguration
from web_api.registry import WebRunRecord, WebRunRegistry
from web_api.schemas import ExperimentRunRequest, OptimizationRunRequest, RunRequest, SweepRunRequest, ValidationRunRequest
from web_api.serialization import to_plain


class WebDemoService:
    """Orchestrates public runtimes for the browser demo without owning domain logic."""

    def __init__(self, registry: WebRunRegistry | None = None) -> None:
        self.registry = registry or WebRunRegistry()

    def baseline_configuration(self) -> dict[str, Any]:
        config = WarehouseConfiguration.baseline()
        return self._configuration_snapshot(config)

    def run_smoke(self, request: RunRequest) -> WebRunRecord:
        return self._run_simulation("smoke", request, scenario_name="Smoke_Baseline")

    def run_baseline(self, request: RunRequest) -> WebRunRecord:
        return self._run_simulation("baseline", request, scenario_name="Official_Config_Validation_Workload")

    def run_experiment(self, request: ExperimentRunRequest) -> WebRunRecord:
        record = self.registry.create("experiment")
        self.registry.mark_running(record.run_id)
        try:
            platform = ExperimentPlatformRuntime()
            definition = self._experiment_definition(record.run_id, request)
            platform.register_experiment(definition)
            results = platform.run_experiment(record.run_id)
            rankings = platform.rank_results(results)
            baseline = results[0]
            comparisons = platform.compare_results(baseline, tuple(results[1:])) if len(results) > 1 else ()
            calibration_report, acceptance = ScientificValidationRuntime().validate_experiment_result(baseline)
            analytics = to_plain(baseline.analytics)
            completed = self.registry.complete(
                record.run_id,
                configuration=baseline.configuration,
                summary={
                    "scenario_count": len(results),
                    "best_rank": rankings[0].to_dict() if rankings else None,
                    "comparison_count": len(comparisons),
                    "acceptance": acceptance.to_dict(),
                    "baseline": self._experiment_summary(baseline),
                },
                analytics=analytics,
                calibration_report=calibration_report.to_dict(),
                timeline={"summary": baseline.timeline_summary.to_dict(), "events": [], "operations": []},
                heatmaps=tuple(analytics.get("heatmaps", ())) if isinstance(analytics, dict) else (),
                exports={
                    "results": tuple(result.to_dict() for result in results),
                    "rankings": tuple(ranking.to_dict() for ranking in rankings),
                    "comparisons": tuple(comparison.to_dict() for comparison in comparisons),
                },
            )
            return completed
        except Exception as exc:
            self.registry.fail(record.run_id, str(exc))
            raise

    def run_sweep(self, request: SweepRunRequest) -> WebRunRecord:
        record = self.registry.create("sweep")
        self.registry.mark_running(record.run_id)
        try:
            platform = ExperimentPlatformRuntime()
            base = ExperimentDefinition(
                experiment_id=record.run_id,
                experiment_name="Web Parameter Sweep",
                description="Small deterministic web parameter sweep",
                baseline=ScenarioDefinition("baseline", "Baseline"),
                replication_count=1,
                seed_policy=SeedPolicy.SEQUENTIAL,
                base_seed=request.seed,
                termination_criteria={"max_events": request.max_events, "inbound_pallets": request.inbound_pallets},
            )
            sweep = SweepDefinition(request.parameter, SweepPolicy.FIXED_VALUES, values=tuple(request.values))
            definition = platform.run_parameter_sweep(base, sweep)
            definition = ExperimentDefinition(
                experiment_id=record.run_id,
                experiment_name=definition.experiment_name,
                description=definition.description,
                baseline=definition.baseline,
                scenarios=definition.scenarios,
                replication_count=1,
                seed_policy=SeedPolicy.SEQUENTIAL,
                base_seed=request.seed,
                termination_criteria={"max_events": request.max_events, "inbound_pallets": request.inbound_pallets},
                metadata=definition.metadata,
            )
            platform.register_experiment(definition)
            results = platform.run_experiment(record.run_id)
            rankings = platform.rank_results(results)
            calibration_report, acceptance = ScientificValidationRuntime().validate_experiment_result(results[0])
            completed = self.registry.complete(
                record.run_id,
                configuration=results[0].configuration,
                summary={
                    "parameter": request.parameter,
                    "values": request.values,
                    "scenario_count": len(results),
                    "acceptance": acceptance.to_dict(),
                },
                analytics=results[0].analytics,
                calibration_report=calibration_report.to_dict(),
                timeline={"summary": results[0].timeline_summary.to_dict(), "events": [], "operations": []},
                heatmaps=tuple(results[0].analytics.get("heatmaps", ())),
                exports={"results": tuple(result.to_dict() for result in results), "rankings": tuple(ranking.to_dict() for ranking in rankings)},
            )
            return completed
        except Exception as exc:
            self.registry.fail(record.run_id, str(exc))
            raise

    def run_optimization(self, request: OptimizationRunRequest) -> WebRunRecord:
        record = self.registry.create("optimization")
        self.registry.mark_running(record.run_id)
        try:
            runtime = OptimizationRuntime()
            problem = self._optimization_problem(record.run_id, request)
            runtime.register_problem(problem)
            result = runtime.run_optimization(record.run_id)
            baseline_result = result.candidate_results[0].experiment_result
            calibration_report, acceptance = ScientificValidationRuntime().validate_experiment_result(baseline_result)
            optimization_payload = result.to_dict()
            completed = self.registry.complete(
                record.run_id,
                configuration=baseline_result.configuration,
                summary={
                    "best_candidate": result.best_candidate.to_dict() if result.best_candidate else None,
                    "candidate_count": len(result.candidate_results),
                    "diagnostics": result.diagnostics.to_dict(),
                    "acceptance": acceptance.to_dict(),
                },
                analytics=baseline_result.analytics,
                optimization_result=optimization_payload,
                calibration_report=calibration_report.to_dict(),
                timeline={"summary": baseline_result.timeline_summary.to_dict(), "events": [], "operations": []},
                heatmaps=tuple(baseline_result.analytics.get("heatmaps", ())),
                exports=optimization_payload,
            )
            return completed
        except Exception as exc:
            self.registry.fail(record.run_id, str(exc))
            raise

    def run_validation(self, request: ValidationRunRequest) -> WebRunRecord:
        if request.run_id:
            existing = self.registry.get(request.run_id)
            record = self.registry.create("validation")
            self.registry.mark_running(record.run_id)
            result = self._result_from_record(existing)
            calibration_report, acceptance = ScientificValidationRuntime().validate_experiment_result(result)
            completed = self.registry.complete(
                record.run_id,
                configuration=existing.configuration,
                summary={
                    "validated_run_id": request.run_id,
                    "source_status": existing.status.value,
                    "acceptance": acceptance.to_dict(),
                    "replay_valid": result.validation.get("replay_valid", False),
                },
                analytics=existing.analytics,
                calibration_report=calibration_report.to_dict(),
                timeline=existing.timeline,
                heatmaps=existing.heatmaps,
                exports={"source_run_id": existing.run_id, "acceptance": acceptance.to_dict()},
            )
            return completed
        smoke = self.run_smoke(RunRequest(inbound_pallets=request.inbound_pallets, seed=request.seed, max_events=request.max_events))
        record = self.registry.create("validation")
        self.registry.mark_running(record.run_id)
        return self.registry.complete(
            record.run_id,
            configuration=smoke.configuration,
            summary={"validated_run_id": smoke.run_id, "source_status": smoke.status.value},
            analytics=smoke.analytics,
            calibration_report=smoke.calibration_report or {},
            timeline=smoke.timeline,
            heatmaps=smoke.heatmaps,
            exports={"source_run": smoke.to_dict()},
        )

    def _result_from_record(self, record: WebRunRecord) -> ExperimentResult:
        report = record.exports.get("report", {}) if isinstance(record.exports, Mapping) else {}
        timeline_summary = record.timeline.get("summary", {}) if isinstance(record.timeline, Mapping) else {}
        validation_status = record.summary.get("validation_status") if isinstance(record.summary, Mapping) else None
        replay_valid = bool(record.summary.get("replay_valid", False)) if isinstance(record.summary, Mapping) else False
        return ExperimentResult(
            experiment_id=record.run_id,
            scenario_id=str(record.summary.get("scenario_id", record.run_type)),
            scenario_name=str(record.summary.get("scenario_name", record.run_type)),
            replication_index=0,
            configuration=record.configuration,
            analytics=record.analytics,
            engineering_score=float(record.summary.get("engineering_score", self._engineering_score(record.analytics))),
            warnings=tuple(report.get("warnings", ())) if isinstance(report, Mapping) else (),
            validation={
                "execution_completed": bool(record.summary.get("run_completed", record.status.value == "completed")),
                "validation_status": validation_status,
                "replay_valid": replay_valid,
            },
            execution_report=report if isinstance(report, Mapping) else {},
            timeline_summary=TimelineSummary(
                event_count=int(timeline_summary.get("event_count", 0)),
                operation_count=int(timeline_summary.get("operation_count", 0)),
                first_time=float(timeline_summary.get("first_time", 0.0)),
                last_time=float(timeline_summary.get("last_time", 0.0)),
            ),
            duration=float(record.summary.get("duration", 0.0)),
            seed=0,
            status=ExperimentStatus.COMPLETED if record.status.value == "completed" else ExperimentStatus.FAILED,
        )

    def export_json(self, run_id: str) -> dict[str, Any]:
        return self.registry.get(run_id).to_dict()

    def export_csv(self, run_id: str) -> str:
        record = self.registry.get(run_id)
        rows = self._candidate_rows(record) or self._kpi_rows(record)
        output = io.StringIO()
        fieldnames = tuple(rows[0].keys()) if rows else ("run_id", "status")
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows or ({"run_id": record.run_id, "status": record.status.value},):
            writer.writerow(row)
        return output.getvalue()

    def _run_simulation(self, run_type: str, request: RunRequest, *, scenario_name: str) -> WebRunRecord:
        record = self.registry.create(run_type)
        self.registry.mark_running(record.run_id)
        try:
            bootstrap = SimulationBootstrap(seed=request.seed, scenario_name=scenario_name, inbound_pallets=request.inbound_pallets)
            engine = bootstrap.build()
            run_result = engine.run(max_events=request.max_events)
            replay_valid = self._verify_replay(
                request=request,
                scenario_name=scenario_name,
                configuration=engine.warehouse_domain.configuration,
                expected_signatures=run_result.timeline_signatures,
            )
            report = run_result.report.to_dict()
            analytics = to_plain(report.get("analytics", {}))
            configuration = self._configuration_snapshot(engine.warehouse_domain.configuration)
            experiment_result = self._result_from_engine(
                record.run_id,
                scenario_name,
                request.seed,
                configuration,
                report,
                analytics,
                engine,
                run_completed=run_result.completed,
                replay_valid=replay_valid,
            )
            calibration_report, acceptance = ScientificValidationRuntime().validate_experiment_result(
                experiment_result,
                configuration=engine.warehouse_domain.configuration,
            )
            completed = self.registry.complete(
                record.run_id,
                configuration=configuration,
                summary={
                    **self._experiment_summary(experiment_result),
                    "acceptance": acceptance.to_dict(),
                    "run_completed": run_result.completed,
                    "replay_valid": replay_valid,
                    "routing_evidence": self._routing_evidence(engine),
                },
                analytics=analytics,
                calibration_report=calibration_report.to_dict(),
                timeline={
                    "summary": experiment_result.timeline_summary.to_dict(),
                    "events": engine.timeline.to_dict(),
                    "operations": engine.timeline.operational_to_dict(),
                },
                heatmaps=tuple(analytics.get("heatmaps", ())) if isinstance(analytics, dict) else (),
                exports={"report": report, "timeline_signatures": run_result.timeline_signatures},
            )
            return completed
        except Exception as exc:
            self.registry.fail(record.run_id, str(exc))
            raise

    def _routing_evidence(self, engine: object) -> dict[str, Any]:
        domain = engine.warehouse_domain
        state = domain.state
        batches = tuple(state.item_batches.values())
        output_kty = tuple(
            kty for kty in state.ktys.values() if "closure_reason" in kty.attributes
        )
        closure_counts: dict[str, int] = {}
        for kty in output_kty:
            reason = str(kty.attributes["closure_reason"])
            closure_counts[reason] = closure_counts.get(reason, 0) + 1
        destination_pure = all(
            state.routes[str(kty.attributes["route_id"])].attributes.get("destination_id")
            == kty.attributes.get("destination_id")
            for kty in output_kty
        )
        assigned_items = sum(
            int(quantity)
            for batch in batches
            for _destination_id, _route_id, quantity in batch.attributes.get("destination_allocations", ())
        )
        output_items = sum(int(kty.attributes.get("fill_count", 0)) for kty in output_kty)
        mixed_batches = sum(
            1
            for batch in batches
            if len(batch.attributes.get("destination_allocations", ())) > 1
        )
        gate_busy_times = [
            float(statistics["busy_time"])
            for resource_id, statistics in domain.operational.statistics_snapshot().items()
            if resource_id.startswith("gate-") and int(statistics["execution_count"]) > 0
        ]
        return {
            "input_batch_count": len(batches),
            "mixed_destination_batch_count": mixed_batches,
            "assigned_items": assigned_items,
            "output_items": output_items,
            "item_conservation": assigned_items == output_items,
            "output_kty_count": len(output_kty),
            "output_destination_count": len(
                {str(kty.attributes["destination_id"]) for kty in output_kty}
            ),
            "destination_pure_output_kty": destination_pure,
            "closure_counts": closure_counts,
            "closure_policy": domain.configuration.output_kty_closure_policy,
            "fill_timeout_hours": domain.configuration.output_kty_fill_timeout_hours,
            "gate_cycle_hours": domain.configuration.truck_cycle_hours,
            "used_gate_busy_times_hours": gate_busy_times,
            "gate_cycle_reservation_applied": all(
                abs(value - domain.configuration.truck_cycle_hours) < 0.000001
                for value in gate_busy_times
            ),
        }

    def _verify_replay(
        self,
        *,
        request: RunRequest,
        scenario_name: str,
        configuration: WarehouseConfiguration,
        expected_signatures: tuple[tuple[object, ...], ...],
    ) -> bool:
        overrides = dict(configuration.scenario_overrides)
        replay_engine = SimulationBootstrap(
            seed=request.seed,
            scenario_name=scenario_name,
            inbound_pallets=request.inbound_pallets,
            configuration_overrides=overrides or None,
        ).build()
        replay_result = replay_engine.run(max_events=request.max_events)
        return replay_result.completed and replay_result.timeline_signatures == expected_signatures

    def _experiment_definition(self, experiment_id: str, request: ExperimentRunRequest) -> ExperimentDefinition:
        scenarios = self._predefined_scenarios()
        selected_ids = set(request.scenario_ids)
        unknown = sorted(selected_ids.difference(scenarios))
        if unknown:
            raise ValueError(f"unsupported scenario_ids: {', '.join(unknown)}")
        selected = tuple(scenario for key, scenario in scenarios.items() if key in selected_ids and key != "baseline")
        return ExperimentDefinition(
            experiment_id=experiment_id,
            experiment_name="Web Demo Experiments",
            description="Predefined engineering experiments for browser demo",
            baseline=scenarios["baseline"],
            scenarios=selected,
            replication_count=1,
            seed_policy=SeedPolicy.SEQUENTIAL,
            base_seed=request.seed,
            termination_criteria={"max_events": request.max_events, "inbound_pallets": request.inbound_pallets},
        )

    def _predefined_scenarios(self) -> dict[str, ScenarioDefinition]:
        return {
            "baseline": ScenarioDefinition("baseline", "Baseline"),
            "more_sorters": ScenarioDefinition("more-sorters", "More Sorters", parameter_overrides={"sorter_count": 19}),
            "more_operators": ScenarioDefinition("more-operators", "More Operators", parameter_overrides={"operator_count": 140}),
            "larger_outbound_buffer": ScenarioDefinition("larger-outbound-buffer", "Larger Outbound Buffer", parameter_overrides={"outbound_buffer_capacity": 3000}),
            "shorter_truck_cycle": ScenarioDefinition("shorter-truck-cycle", "Shorter Truck Cycle", parameter_overrides={"truck_cycle_hours": 1.8}),
            "higher_queue_capacity": ScenarioDefinition("higher-queue-capacity", "Higher Queue Capacity", parameter_overrides={"queue_capacity": 15000}),
            "higher_packing_speed": ScenarioDefinition("higher-packing-speed", "Higher Packing Speed", parameter_overrides={"packing_time": 0.002}),
            "higher_closing_speed": ScenarioDefinition("higher-closing-speed", "Higher Closing Speed", parameter_overrides={"closing_time": 0.0015}),
        }

    def _optimization_problem(self, problem_id: str, request: OptimizationRunRequest) -> OptimizationProblemDefinition:
        return OptimizationProblemDefinition(
            problem_id=problem_id,
            problem_name="Web Demo Optimization",
            description="Small deterministic optimization search for demo use",
            baseline_scenario=ScenarioDefinition("baseline", "Baseline"),
            decision_variables=(
                DecisionVariable("sorter_count", DecisionVariableType.INTEGER, lower_bound=18, upper_bound=19, default=18),
                DecisionVariable("buffer_capacity", DecisionVariableType.INTEGER, lower_bound=2000, upper_bound=3000, default=2000),
            ),
            objectives=(
                OptimizationObjective("engineering", ObjectiveType.MAXIMIZE_ENGINEERING_SCORE, ObjectiveDirection.MAXIMIZE, 0.50),
                OptimizationObjective("throughput", ObjectiveType.MAXIMIZE_THROUGHPUT, ObjectiveDirection.MAXIMIZE, 0.25),
                OptimizationObjective("cycle", ObjectiveType.MINIMIZE_CYCLE_TIME, ObjectiveDirection.MINIMIZE, 0.25),
            ),
            constraints=(
                OptimizationConstraint(
                    "engineering-minimum",
                    "engineering_score",
                    OptimizationConstraintType.PERFORMANCE_MINIMUM,
                    lower_bound=1.0,
                ),
            ),
            candidate_generation_policy=CandidateGenerationPolicy(
                method=CandidateGenerationMethod.GRID_SEARCH,
                max_candidates=request.max_candidates,
                parameter_ranges={"sorter_count": (18, 19), "buffer_capacity": (2000, 3000)},
                random_seed=request.seed,
                include_baseline=True,
            ),
            evaluation_policy={"max_events": request.max_events, "inbound_pallets": request.inbound_pallets},
            seed_policy=SeedPolicy.FIXED,
            termination_criteria={
                "max_candidates": request.max_candidates,
                "max_evaluations": request.max_evaluations,
                "max_failed_candidates": 1,
            },
        )

    def _result_from_engine(
        self,
        experiment_id: str,
        scenario_name: str,
        seed: int,
        configuration: Mapping[str, Any],
        report: Mapping[str, Any],
        analytics: Mapping[str, Any],
        engine: object,
        *,
        run_completed: bool,
        replay_valid: bool,
    ) -> ExperimentResult:
        return ExperimentResult(
            experiment_id=experiment_id,
            scenario_id=scenario_name.lower().replace(" ", "-"),
            scenario_name=scenario_name,
            replication_index=0,
            configuration=configuration,
            analytics=analytics,
            engineering_score=self._engineering_score(analytics),
            warnings=tuple(report.get("warnings", ())),
            validation={
                "execution_completed": report.get("execution_completed"),
                "validation_status": report.get("validation_status"),
                "analytics_status": analytics.get("validation", {}).get("status") if isinstance(analytics, dict) else None,
                "replay_valid": replay_valid,
            },
            execution_report=report,
            timeline_summary=TimelineSummary(
                event_count=len(engine.timeline.entries),
                operation_count=len(engine.timeline.operational_entries),
                first_time=engine.timeline.entries[0].simulation_time if engine.timeline.entries else 0.0,
                last_time=engine.timeline.entries[-1].simulation_time if engine.timeline.entries else 0.0,
            ),
            duration=float(report.get("simulation_duration", 0.0)),
            seed=seed,
            status=ExperimentStatus.COMPLETED if run_completed else ExperimentStatus.FAILED,
        )

    def _experiment_summary(self, result: ExperimentResult) -> dict[str, Any]:
        items_completed = result.kpi_value("completed_items")
        items_per_kty = float(result.configuration.get("items_per_kty", 27) or 27)
        inbound_kty_completed = items_completed / items_per_kty if items_per_kty else 0.0
        return {
            "scenario_id": result.scenario_id,
            "scenario_name": result.scenario_name,
            "status": result.status.value if hasattr(result.status, "value") else str(result.status),
            "engineering_score": result.engineering_score,
            "duration": result.duration,
            "events_executed": result.execution_report.get("events_executed", result.timeline_summary.event_count),
            "virtual_time": result.execution_report.get("virtual_time", result.duration),
            "items_completed": items_completed,
            "inbound_kty_completed": inbound_kty_completed,
            "kty_entities_completed": result.kpi_value("completed_kty"),
            "truck_equivalents_required": result.kpi_value("completed_trucks"),
            "truck_capacity_equivalents": result.kpi_value("truck_capacity_equivalents"),
            "truck_dispatch_events": result.kpi_value("truck_dispatch_events"),
            "validation_status": result.validation.get("validation_status"),
            "timeline_events": result.timeline_summary.event_count,
            "timeline_operations": result.timeline_summary.operation_count,
        }

    def _engineering_score(self, analytics: Mapping[str, Any]) -> float:
        scores = analytics.get("engineering_scores", ()) if isinstance(analytics, Mapping) else ()
        values = [float(score.get("score", 0.0)) for score in scores if isinstance(score, Mapping)]
        return sum(values) / len(values) if values else 0.0

    def _configuration_snapshot(self, configuration: WarehouseConfiguration) -> dict[str, Any]:
        return {name: to_plain(getattr(configuration, name)) for name in WarehouseConfiguration.__dataclass_fields__}

    def _candidate_rows(self, record: WebRunRecord) -> list[dict[str, Any]]:
        optimization = record.optimization_result or {}
        ranking = optimization.get("ranking", []) if isinstance(optimization, Mapping) else []
        return [
            {
                "run_id": record.run_id,
                "rank": item.get("rank"),
                "candidate_id": item.get("candidate_id"),
                "score": item.get("score"),
                "objective_score": item.get("objective_score"),
                "engineering_score": item.get("engineering_score"),
                "feasible": item.get("feasible"),
            }
            for item in ranking
            if isinstance(item, Mapping)
        ]

    def _kpi_rows(self, record: WebRunRecord) -> list[dict[str, Any]]:
        kpis = record.analytics.get("kpis", {}) if isinstance(record.analytics, Mapping) else {}
        rows: list[dict[str, Any]] = []
        for name, windows in kpis.items():
            if not isinstance(windows, Mapping):
                continue
            entire = windows.get("entire_simulation", {})
            if isinstance(entire, Mapping):
                rows.append({"run_id": record.run_id, "kpi": name, "value": entire.get("value"), "unit": entire.get("unit")})
        return rows

    def json_export_text(self, run_id: str) -> str:
        return json.dumps(self.export_json(run_id), sort_keys=True, indent=2)
