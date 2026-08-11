"""Structured in-memory experiment storage."""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

from experiments.models import ExperimentDefinition, ExperimentReport, ExperimentResult


@dataclass(frozen=True, slots=True)
class StoredExperiment:
    definition: ExperimentDefinition
    results: tuple[ExperimentResult, ...] = ()
    report: ExperimentReport | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "results", tuple(self.results))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    def to_dict(self) -> dict[str, object]:
        return {
            "definition": self.definition.to_dict(),
            "results": tuple(result.to_dict() for result in self.results),
            "report": self.report.to_dict() if self.report else None,
            "metadata": dict(self.metadata),
        }


class ExperimentStorage:
    """Stores experiment metadata, results, analytics and reports."""

    def __init__(self) -> None:
        self._experiments: dict[str, StoredExperiment] = {}

    def store_definition(self, definition: ExperimentDefinition) -> None:
        self._experiments[definition.experiment_id] = StoredExperiment(definition=definition, metadata=definition.metadata)

    def store_results(self, experiment_id: str, results: tuple[ExperimentResult, ...]) -> None:
        stored = self.get(experiment_id)
        self._experiments[experiment_id] = StoredExperiment(
            definition=stored.definition,
            results=tuple(results),
            report=stored.report,
            metadata=stored.metadata,
        )

    def store_report(self, experiment_id: str, report: ExperimentReport) -> None:
        stored = self.get(experiment_id)
        self._experiments[experiment_id] = StoredExperiment(
            definition=stored.definition,
            results=stored.results,
            report=report,
            metadata=stored.metadata,
        )

    def get(self, experiment_id: str) -> StoredExperiment:
        try:
            return self._experiments[experiment_id]
        except KeyError as exc:
            raise KeyError(f"experiment not stored: {experiment_id}") from exc

    def list(self) -> tuple[StoredExperiment, ...]:
        return tuple(sorted(self._experiments.values(), key=lambda stored: stored.definition.experiment_id))

    def export_objects(self, experiment_id: str) -> dict[str, object]:
        return self.get(experiment_id).to_dict()

    def export_json(self, experiment_id: str) -> str:
        return json.dumps(self.export_objects(experiment_id), sort_keys=True)

    def export_csv(self, experiment_id: str) -> str:
        stored = self.get(experiment_id)
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=("experiment_id", "scenario_id", "replication_index", "seed", "status", "engineering_score", "duration"),
        )
        writer.writeheader()
        for result in stored.results:
            writer.writerow(
                {
                    "experiment_id": result.experiment_id,
                    "scenario_id": result.scenario_id,
                    "replication_index": result.replication_index,
                    "seed": result.seed,
                    "status": result.status.value,
                    "engineering_score": result.engineering_score,
                    "duration": result.duration,
                }
            )
        return output.getvalue()
