"""Experiment validation runtime."""

from __future__ import annotations

from experiments.models import ExperimentDefinition, ExperimentResult, ExperimentStatus
from experiments.overrides import ParameterOverrideRuntime


class ExperimentValidationRuntime:
    """Stops invalid experiments before execution."""

    def __init__(self, overrides: ParameterOverrideRuntime | None = None) -> None:
        self.overrides = overrides or ParameterOverrideRuntime()

    def validate_definition(self, definition: ExperimentDefinition, *, existing_ids: set[str] | None = None) -> dict[str, object]:
        errors: list[str] = []
        existing = existing_ids or set()
        if definition.experiment_id in existing:
            errors.append(f"duplicate experiment id: {definition.experiment_id}")
        if definition.replication_count <= 0:
            errors.append("replication_count must be positive")
        scenario_ids = [scenario.scenario_id for scenario in definition.all_scenarios()]
        if len(scenario_ids) != len(set(scenario_ids)):
            errors.append("duplicate scenario ids inside experiment")
        try:
            self.overrides.expand(definition.parameter_overrides)
            for scenario in definition.all_scenarios():
                self.overrides.expand({**definition.parameter_overrides, **dict(scenario.parameter_overrides)})
        except Exception as exc:
            errors.append(str(exc))
        if "max_events" in definition.termination_criteria and int(definition.termination_criteria["max_events"]) <= 0:
            errors.append("max_events must be positive")
        if errors:
            raise ValueError("; ".join(errors))
        return {
            "status": ExperimentStatus.VALIDATED.value,
            "scenario_count": len(scenario_ids),
            "replication_count": definition.replication_count,
            "seed_policy": definition.seed_policy.value,
        }

    def validate_result(self, result: ExperimentResult) -> dict[str, object]:
        errors: list[str] = []
        if result.status != ExperimentStatus.COMPLETED:
            errors.append(f"simulation did not complete: {result.status.value}")
        if not result.analytics:
            errors.append("analytics snapshot missing")
        if result.execution_report.get("validation_status") != "passed":
            errors.append("execution validation did not pass")
        if result.timeline_summary.event_count <= 0:
            errors.append("timeline summary is empty")
        if errors:
            raise ValueError("; ".join(errors))
        return {"status": ExperimentStatus.VALIDATED.value, "result_id": self.result_id(result)}

    def result_id(self, result: ExperimentResult) -> str:
        return f"{result.experiment_id}:{result.scenario_id}:{result.replication_index}"
