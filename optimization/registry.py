"""Optimization problem and algorithm registries."""

from __future__ import annotations

from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Any, Mapping

from optimization.models import (
    CandidateGenerationMethod,
    OptimizationAlgorithmDescriptor,
    OptimizationProblemDefinition,
    OptimizationStatus,
)


@dataclass(frozen=True, slots=True)
class OptimizationProblemRegistryEntry:
    definition: OptimizationProblemDefinition
    version: int
    status: OptimizationStatus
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


class OptimizationProblemRegistry:
    """Owns problem registration and status."""

    def __init__(self) -> None:
        self._entries: dict[str, OptimizationProblemRegistryEntry] = {}

    def register(self, definition: OptimizationProblemDefinition) -> OptimizationProblemRegistryEntry:
        if definition.problem_id in self._entries:
            raise ValueError(f"duplicate optimization problem: {definition.problem_id}")
        entry = OptimizationProblemRegistryEntry(definition, 1, OptimizationStatus.CREATED, definition.metadata)
        self._entries[definition.problem_id] = entry
        return entry

    def remove(self, problem_id: str) -> OptimizationProblemRegistryEntry:
        try:
            return self._entries.pop(problem_id)
        except KeyError as exc:
            raise KeyError(f"optimization problem not registered: {problem_id}") from exc

    def get(self, problem_id: str) -> OptimizationProblemRegistryEntry:
        try:
            return self._entries[problem_id]
        except KeyError as exc:
            raise KeyError(f"optimization problem not registered: {problem_id}") from exc

    def update_status(self, problem_id: str, status: OptimizationStatus) -> OptimizationProblemRegistryEntry:
        entry = self.get(problem_id)
        updated = replace(entry, status=status)
        self._entries[problem_id] = updated
        return updated

    def list(self) -> tuple[OptimizationProblemRegistryEntry, ...]:
        return tuple(sorted(self._entries.values(), key=lambda entry: entry.definition.problem_id))


class OptimizationAlgorithmRegistry:
    """Owns search algorithm descriptors and extension points."""

    def __init__(self) -> None:
        self._algorithms: dict[str, OptimizationAlgorithmDescriptor] = {}
        self._register_defaults()

    def register(self, descriptor: OptimizationAlgorithmDescriptor) -> None:
        self._algorithms[descriptor.algorithm_id] = descriptor

    def get(self, algorithm_id: str) -> OptimizationAlgorithmDescriptor:
        try:
            return self._algorithms[algorithm_id]
        except KeyError as exc:
            raise KeyError(f"optimization algorithm not registered: {algorithm_id}") from exc

    def list(self) -> tuple[OptimizationAlgorithmDescriptor, ...]:
        return tuple(sorted(self._algorithms.values(), key=lambda descriptor: descriptor.algorithm_id))

    def _register_defaults(self) -> None:
        for algorithm_id, name, method, description in (
            ("grid_search", "Deterministic Grid Search", CandidateGenerationMethod.GRID_SEARCH, "Enumerates deterministic parameter grids."),
            ("parameter_sweep", "Parameter Sweep Search", CandidateGenerationMethod.PARAMETER_SWEEP, "Evaluates one-parameter scenario sets."),
            ("recommendation_search", "Engineering Recommendation Search", CandidateGenerationMethod.RECOMMENDATION_DERIVED, "Builds candidates from analytics recommendations."),
            ("random_search", "Random Search", CandidateGenerationMethod.RANDOM_SEARCH, "Samples deterministic pseudo-random candidates."),
            ("bounded_random_search", "Bounded Random Search", CandidateGenerationMethod.BOUNDED_RANDOM_SEARCH, "Samples within decision variable bounds."),
            ("heuristic_search", "Heuristic Search", CandidateGenerationMethod.HEURISTIC, "Uses conservative engineering heuristics."),
            ("sequential_search", "Sequential Search", CandidateGenerationMethod.SEQUENTIAL, "Evaluates generated candidates sequentially."),
        ):
            self.register(OptimizationAlgorithmDescriptor(algorithm_id, name, method, "active", description))
        for algorithm_id, name in (
            ("or_tools_lp", "Future OR-Tools Linear Programming"),
            ("or_tools_mip", "Future OR-Tools Mixed Integer Programming"),
            ("genetic_algorithm", "Future Genetic Algorithm"),
            ("simulated_annealing", "Future Simulated Annealing"),
            ("hill_climbing", "Future Hill Climbing"),
            ("tabu_search", "Future Tabu Search"),
            ("particle_swarm", "Future Particle Swarm"),
            ("bayesian_optimization", "Future Bayesian Optimization"),
            ("monte_carlo", "Future Monte Carlo"),
        ):
            self.register(
                OptimizationAlgorithmDescriptor(
                    algorithm_id,
                    name,
                    CandidateGenerationMethod.SEQUENTIAL,
                    "future_extension",
                    "Interface placeholder only; not implemented in P9.",
                    future_extension=True,
                )
            )
