"""Deterministic seed generation for experiment execution."""

from __future__ import annotations

import hashlib

from experiments.models import ExperimentDefinition, ScenarioDefinition, SeedPolicy


class SeedRuntime:
    """Generates reproducible seeds without hidden random state."""

    def seed_for(
        self,
        experiment: ExperimentDefinition,
        scenario: ScenarioDefinition,
        replication_index: int,
    ) -> int:
        if experiment.seed_policy == SeedPolicy.FIXED:
            return experiment.base_seed
        if experiment.seed_policy == SeedPolicy.SEQUENTIAL:
            scenario_offset = abs(self._hash(scenario.scenario_id)) % 10000
            return experiment.base_seed + scenario_offset + replication_index
        if experiment.seed_policy == SeedPolicy.HASH:
            return self._hash(f"{experiment.experiment_id}:{scenario.scenario_id}:{replication_index}")
        if experiment.seed_policy == SeedPolicy.EXPERIMENT:
            return self._hash(experiment.experiment_id) + replication_index
        if experiment.seed_policy == SeedPolicy.FUTURE_MONTE_CARLO:
            return self._hash(f"future-monte-carlo:{experiment.experiment_id}:{scenario.scenario_id}:{replication_index}")
        raise ValueError(f"unsupported seed policy: {experiment.seed_policy}")

    def _hash(self, value: str) -> int:
        digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
        return int(digest[:12], 16) % 2_147_483_647
