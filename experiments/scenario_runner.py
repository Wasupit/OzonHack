"""Scenario runner: one scenario, one fresh simulation."""

from __future__ import annotations

from experiments.models import ExperimentResult, ExperimentStatus, ScenarioRunRequest, TimelineSummary
from experiments.overrides import ParameterOverrideRuntime
from integration.bootstrap import SimulationBootstrap
from warehouse import WarehouseConfiguration


class ScenarioRunner:
    """Owns configuration override, seed assignment and one simulation execution."""

    def __init__(self, overrides: ParameterOverrideRuntime | None = None) -> None:
        self.overrides = overrides or ParameterOverrideRuntime()

    def run(self, request: ScenarioRunRequest) -> ExperimentResult:
        expanded_overrides = self.overrides.expand(request.scenario.parameter_overrides)
        configuration = self.overrides.apply(WarehouseConfiguration.baseline(), expanded_overrides)
        config_snapshot = self.overrides.snapshot(configuration)
        bootstrap = SimulationBootstrap(
            seed=request.seed,
            scenario_name=request.scenario.scenario_name,
            inbound_pallets=request.inbound_pallets,
            configuration_overrides=expanded_overrides,
        )
        engine = bootstrap.build()
        run_result = engine.run(max_events=request.max_events)
        report = run_result.report.to_dict()
        analytics = report["analytics"]
        status = ExperimentStatus.COMPLETED if run_result.completed else ExperimentStatus.FAILED
        return ExperimentResult(
            experiment_id=request.experiment_id,
            scenario_id=request.scenario.scenario_id,
            scenario_name=request.scenario.scenario_name,
            replication_index=request.replication_index,
            configuration=config_snapshot,
            analytics=analytics,
            engineering_score=self._engineering_score(analytics),
            warnings=tuple(report.get("warnings", ())),
            validation={
                "execution_completed": report.get("execution_completed"),
                "validation_status": report.get("validation_status"),
                "analytics_status": analytics.get("validation", {}).get("status") if isinstance(analytics, dict) else None,
            },
            execution_report=report,
            timeline_summary=TimelineSummary(
                event_count=len(engine.timeline.entries),
                operation_count=len(engine.timeline.operational_entries),
                first_time=engine.timeline.entries[0].simulation_time if engine.timeline.entries else 0.0,
                last_time=engine.timeline.entries[-1].simulation_time if engine.timeline.entries else 0.0,
            ),
            duration=float(report["simulation_duration"]),
            seed=request.seed,
            status=status,
        )

    def _engineering_score(self, analytics: object) -> float:
        if not isinstance(analytics, dict):
            return 0.0
        scores = analytics.get("engineering_scores", ())
        values = [float(score.get("score", 0.0)) for score in scores if isinstance(score, dict)]
        return sum(values) / len(values) if values else 0.0
