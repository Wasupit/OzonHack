"""Experiment manager public orchestration API."""

from __future__ import annotations

from experiments.comparison import ExperimentComparisonRuntime
from experiments.models import (
    ExperimentComparison,
    ExperimentDefinition,
    ExperimentReport,
    ExperimentResult,
    ExperimentStatus,
    RankedExperimentResult,
    RankingCriterion,
    ScenarioDefinition,
    SweepDefinition,
)
from experiments.ranking import ExperimentRankingRuntime
from experiments.registry import ExperimentRegistry
from experiments.runner import BatchRunner, ExperimentRunner
from experiments.storage import ExperimentStorage
from experiments.sweeps import ParameterSweepRuntime
from experiments.validation import ExperimentValidationRuntime


class ExperimentManager:
    """Owns registration, validation, execution, storage, comparison and export."""

    def __init__(
        self,
        *,
        registry: ExperimentRegistry | None = None,
        storage: ExperimentStorage | None = None,
        validation: ExperimentValidationRuntime | None = None,
        runner: ExperimentRunner | None = None,
        batch_runner: BatchRunner | None = None,
        comparison: ExperimentComparisonRuntime | None = None,
        ranking: ExperimentRankingRuntime | None = None,
        sweeps: ParameterSweepRuntime | None = None,
    ) -> None:
        self.registry = registry or ExperimentRegistry()
        self.storage = storage or ExperimentStorage()
        self.validation = validation or ExperimentValidationRuntime()
        self.runner = runner or ExperimentRunner(storage=self.storage, validation=self.validation)
        self.batch_runner = batch_runner or BatchRunner(self.runner)
        self.comparison = comparison or ExperimentComparisonRuntime()
        self.ranking = ranking or ExperimentRankingRuntime()
        self.sweeps = sweeps or ParameterSweepRuntime()

    def create_experiment(
        self,
        experiment_id: str,
        experiment_name: str,
        *,
        description: str = "",
        baseline: ScenarioDefinition | None = None,
        scenarios: tuple[ScenarioDefinition, ...] = (),
        **kwargs: object,
    ) -> ExperimentDefinition:
        return ExperimentDefinition(
            experiment_id=experiment_id,
            experiment_name=experiment_name,
            description=description,
            baseline=baseline or ScenarioDefinition("baseline", "Baseline"),
            scenarios=scenarios,
            **kwargs,
        )

    def register_experiment(self, definition: ExperimentDefinition) -> ExperimentDefinition:
        self.validation.validate_definition(definition, existing_ids={entry.definition.experiment_id for entry in self.registry.list()})
        self.registry.register(definition)
        self.storage.store_definition(definition)
        return definition

    def remove_experiment(self, experiment_id: str) -> None:
        self.registry.remove(experiment_id)

    def load_experiment(self, experiment_id: str) -> ExperimentDefinition:
        return self.registry.get(experiment_id).definition

    def validate_experiment(self, definition: ExperimentDefinition) -> dict[str, object]:
        return self.validation.validate_definition(definition)

    def register_scenario(self, experiment_id: str, scenario: ScenarioDefinition) -> ExperimentDefinition:
        entry = self.registry.get(experiment_id)
        definition = entry.definition
        updated = ExperimentDefinition(
            experiment_id=definition.experiment_id,
            experiment_name=definition.experiment_name,
            description=definition.description,
            baseline=definition.baseline,
            scenarios=(*definition.scenarios, scenario),
            parameter_overrides=definition.parameter_overrides,
            replication_count=definition.replication_count,
            seed_policy=definition.seed_policy,
            base_seed=definition.base_seed,
            termination_criteria=definition.termination_criteria,
            comparison_rules=definition.comparison_rules,
            tags=definition.tags,
            metadata=definition.metadata,
        )
        self.registry.remove(experiment_id)
        self.registry.register(updated)
        self.storage.store_definition(updated)
        return updated

    def execute_experiment(self, experiment_id: str) -> tuple[ExperimentResult, ...]:
        definition = self.load_experiment(experiment_id)
        self.registry.update_status(experiment_id, ExperimentStatus.RUNNING)
        try:
            results = self.runner.execute(definition)
        except Exception:
            self.registry.update_status(experiment_id, ExperimentStatus.FAILED)
            raise
        self.registry.update_status(experiment_id, ExperimentStatus.COMPLETED)
        return results

    def run_batch(self, experiment_ids: tuple[str, ...]) -> tuple[ExperimentResult, ...]:
        definitions = tuple(self.load_experiment(experiment_id) for experiment_id in experiment_ids)
        return self.batch_runner.run_batch(definitions)

    def run_parameter_sweep(
        self,
        base_definition: ExperimentDefinition,
        sweep: SweepDefinition,
    ) -> ExperimentDefinition:
        scenarios = self.sweeps.generate(base_definition.baseline, sweep)
        return ExperimentDefinition(
            experiment_id=f"{base_definition.experiment_id}-sweep",
            experiment_name=f"{base_definition.experiment_name} Sweep",
            description=f"Parameter sweep generated from {base_definition.experiment_id}",
            baseline=base_definition.baseline,
            scenarios=scenarios,
            parameter_overrides=base_definition.parameter_overrides,
            replication_count=base_definition.replication_count,
            seed_policy=base_definition.seed_policy,
            base_seed=base_definition.base_seed,
            termination_criteria=base_definition.termination_criteria,
            comparison_rules=base_definition.comparison_rules,
            tags=(*base_definition.tags, "parameter_sweep"),
            metadata={"source_experiment": base_definition.experiment_id, "sweep_parameter": sweep.parameter},
        )

    def compare_results(self, baseline: ExperimentResult, scenarios: tuple[ExperimentResult, ...]) -> tuple[ExperimentComparison, ...]:
        return self.comparison.compare_many(baseline, scenarios)

    def rank_results(
        self,
        results: tuple[ExperimentResult, ...],
        criteria: tuple[RankingCriterion, ...] | None = None,
    ) -> tuple[RankedExperimentResult, ...]:
        return self.ranking.rank(results, criteria)

    def export_results(self, experiment_id: str, *, format: str = "objects") -> object:
        if format == "json":
            return self.storage.export_json(experiment_id)
        if format == "csv":
            return self.storage.export_csv(experiment_id)
        if format == "objects":
            return self.storage.export_objects(experiment_id)
        raise ValueError(f"unsupported export format: {format}")

    def experiment_report(self, experiment_id: str) -> ExperimentReport | None:
        return self.storage.get(experiment_id).report
