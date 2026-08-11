"""Replication runtime for deterministic repeated scenario execution."""

from __future__ import annotations

from experiments.models import ExperimentDefinition, ExperimentResult, ScenarioDefinition, ScenarioRunRequest
from experiments.scenario_runner import ScenarioRunner
from experiments.seeds import SeedRuntime


class ReplicationRuntime:
    """Executes identical scenarios with deterministic seed policy."""

    def __init__(self, scenario_runner: ScenarioRunner | None = None, seeds: SeedRuntime | None = None) -> None:
        self.scenario_runner = scenario_runner or ScenarioRunner()
        self.seeds = seeds or SeedRuntime()

    def run(
        self,
        experiment: ExperimentDefinition,
        scenario: ScenarioDefinition,
        *,
        max_events: int,
        inbound_pallets: int,
    ) -> tuple[ExperimentResult, ...]:
        results: list[ExperimentResult] = []
        for replication_index in range(experiment.replication_count):
            seed = self.seeds.seed_for(experiment, scenario, replication_index)
            request = ScenarioRunRequest(
                experiment_id=experiment.experiment_id,
                scenario=scenario,
                replication_index=replication_index,
                seed=seed,
                max_events=max_events,
                inbound_pallets=inbound_pallets,
            )
            results.append(self.scenario_runner.run(request))
        return tuple(results)
