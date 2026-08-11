"""Experiment and batch runners."""

from __future__ import annotations

from experiments.comparison import ExperimentComparisonRuntime
from experiments.models import ExperimentDefinition, ExperimentResult, ExperimentStatus
from experiments.ranking import ExperimentRankingRuntime
from experiments.replication import ReplicationRuntime
from experiments.report import ExperimentReportRuntime
from experiments.storage import ExperimentStorage
from experiments.validation import ExperimentValidationRuntime


class ExperimentRunner:
    """Executes one experiment definition end to end."""

    def __init__(
        self,
        *,
        replication: ReplicationRuntime | None = None,
        storage: ExperimentStorage | None = None,
        validation: ExperimentValidationRuntime | None = None,
        ranking: ExperimentRankingRuntime | None = None,
        reports: ExperimentReportRuntime | None = None,
    ) -> None:
        self.replication = replication or ReplicationRuntime()
        self.storage = storage or ExperimentStorage()
        self.validation = validation or ExperimentValidationRuntime()
        self.ranking = ranking or ExperimentRankingRuntime()
        self.reports = reports or ExperimentReportRuntime()

    def execute(self, definition: ExperimentDefinition) -> tuple[ExperimentResult, ...]:
        self.validation.validate_definition(definition)
        self.storage.store_definition(definition)
        max_events = int(definition.termination_criteria.get("max_events", 20000))
        inbound_pallets = int(definition.termination_criteria.get("inbound_pallets", 2))
        results: list[ExperimentResult] = []
        for scenario in definition.all_scenarios():
            try:
                results.extend(
                    self.replication.run(
                        definition,
                        scenario,
                        max_events=max_events,
                        inbound_pallets=inbound_pallets,
                    )
                )
            except Exception as exc:
                raise RuntimeError(f"experiment scenario failed: {definition.experiment_id}/{scenario.scenario_id}") from exc
        completed = tuple(results)
        for result in completed:
            self.validation.validate_result(result)
        self.storage.store_results(definition.experiment_id, completed)
        rankings = self.ranking.rank(completed)
        self.storage.store_report(definition.experiment_id, self.reports.generate(definition, completed, rankings))
        return completed


class BatchRunner:
    """Runs many experiments sequentially with deterministic isolation."""

    def __init__(self, runner: ExperimentRunner | None = None) -> None:
        self.runner = runner or ExperimentRunner()

    def run_batch(self, definitions: tuple[ExperimentDefinition, ...]) -> tuple[ExperimentResult, ...]:
        results: list[ExperimentResult] = []
        for definition in definitions:
            results.extend(self.runner.execute(definition))
        return tuple(results)

    def run_parameter_sweep(self, definition: ExperimentDefinition) -> tuple[ExperimentResult, ...]:
        return self.runner.execute(definition)


class ExperimentExecutionFailure(RuntimeError):
    """Experiment execution failed before a completed result was produced."""

    def __init__(self, message: str, *, status: ExperimentStatus = ExperimentStatus.FAILED) -> None:
        super().__init__(message)
        self.status = status
