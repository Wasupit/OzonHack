"""Top-level experiment platform runtime."""

from __future__ import annotations

from experiments.manager import ExperimentManager
from experiments.models import (
    ExperimentComparison,
    ExperimentDefinition,
    ExperimentResult,
    RankedExperimentResult,
    RankingCriterion,
    ScenarioDefinition,
    SweepDefinition,
)


class ExperimentPlatformRuntime:
    """Owns engineering experiments and never mutates simulation runtime state."""

    def __init__(self, manager: ExperimentManager | None = None) -> None:
        self.manager = manager or ExperimentManager()

    def create_experiment(self, *args: object, **kwargs: object) -> ExperimentDefinition:
        return self.manager.create_experiment(*args, **kwargs)

    def register_experiment(self, definition: ExperimentDefinition) -> ExperimentDefinition:
        return self.manager.register_experiment(definition)

    def register_scenario(self, experiment_id: str, scenario: ScenarioDefinition) -> ExperimentDefinition:
        return self.manager.register_scenario(experiment_id, scenario)

    def run_experiment(self, experiment_id: str) -> tuple[ExperimentResult, ...]:
        return self.manager.execute_experiment(experiment_id)

    def run_batch(self, experiment_ids: tuple[str, ...]) -> tuple[ExperimentResult, ...]:
        return self.manager.run_batch(experiment_ids)

    def run_parameter_sweep(self, base_definition: ExperimentDefinition, sweep: SweepDefinition) -> ExperimentDefinition:
        return self.manager.run_parameter_sweep(base_definition, sweep)

    def compare_results(self, baseline: ExperimentResult, scenarios: tuple[ExperimentResult, ...]) -> tuple[ExperimentComparison, ...]:
        return self.manager.compare_results(baseline, scenarios)

    def rank_results(
        self,
        results: tuple[ExperimentResult, ...],
        criteria: tuple[RankingCriterion, ...] | None = None,
    ) -> tuple[RankedExperimentResult, ...]:
        return self.manager.rank_results(results, criteria)

    def export_results(self, experiment_id: str, *, format: str = "objects") -> object:
        return self.manager.export_results(experiment_id, format=format)
