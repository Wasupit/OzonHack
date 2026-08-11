"""Experiment registry with versions, metadata and status."""

from __future__ import annotations

from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Any, Mapping

from experiments.models import ExperimentDefinition, ExperimentStatus


@dataclass(frozen=True, slots=True)
class ExperimentRegistryEntry:
    definition: ExperimentDefinition
    version: int
    status: ExperimentStatus
    metadata: Mapping[str, Any]

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    def to_dict(self) -> dict[str, object]:
        return {
            "definition": self.definition.to_dict(),
            "version": self.version,
            "status": self.status.value,
            "metadata": dict(self.metadata),
        }


class ExperimentRegistry:
    """Owns experiment registration and lookup."""

    def __init__(self) -> None:
        self._entries: dict[str, ExperimentRegistryEntry] = {}

    def register(self, definition: ExperimentDefinition) -> ExperimentRegistryEntry:
        if definition.experiment_id in self._entries:
            raise ValueError(f"duplicate experiment id: {definition.experiment_id}")
        entry = ExperimentRegistryEntry(
            definition=definition,
            version=1,
            status=ExperimentStatus.CREATED,
            metadata=definition.metadata,
        )
        self._entries[definition.experiment_id] = entry
        return entry

    def remove(self, experiment_id: str) -> ExperimentRegistryEntry:
        try:
            return self._entries.pop(experiment_id)
        except KeyError as exc:
            raise KeyError(f"experiment not registered: {experiment_id}") from exc

    def get(self, experiment_id: str) -> ExperimentRegistryEntry:
        try:
            return self._entries[experiment_id]
        except KeyError as exc:
            raise KeyError(f"experiment not registered: {experiment_id}") from exc

    def update_status(self, experiment_id: str, status: ExperimentStatus) -> ExperimentRegistryEntry:
        entry = self.get(experiment_id)
        updated = replace(entry, status=status)
        self._entries[experiment_id] = updated
        return updated

    def list(self) -> tuple[ExperimentRegistryEntry, ...]:
        return tuple(sorted(self._entries.values(), key=lambda entry: entry.definition.experiment_id))

    def exists(self, experiment_id: str) -> bool:
        return experiment_id in self._entries
