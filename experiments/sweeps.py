"""Parameter sweep and experiment matrix generation."""

from __future__ import annotations

from itertools import product
from math import log10
from typing import Any, Mapping

from experiments.models import ScenarioDefinition, SweepDefinition, SweepPolicy
from experiments.overrides import ParameterOverrideRuntime


class ParameterSweepRuntime:
    """Generates deterministic scenario sets for parameter sweeps."""

    def __init__(self, overrides: ParameterOverrideRuntime | None = None) -> None:
        self.overrides = overrides or ParameterOverrideRuntime()

    def generate(self, base_scenario: ScenarioDefinition, sweep: SweepDefinition) -> tuple[ScenarioDefinition, ...]:
        values = self.values_for(sweep)
        scenarios: list[ScenarioDefinition] = []
        for index, value in enumerate(values):
            scenario_overrides = {**dict(base_scenario.parameter_overrides), sweep.parameter: value}
            expanded = self.overrides.expand(scenario_overrides)
            scenarios.append(
                ScenarioDefinition(
                    scenario_id=f"{base_scenario.scenario_id}-{sweep.parameter}-{index:03d}",
                    scenario_name=f"{base_scenario.scenario_name} {sweep.parameter}={value}",
                    description=f"Parameter sweep for {sweep.parameter}",
                    parameter_overrides=expanded,
                    group=sweep.group,
                    tags=(*base_scenario.tags, "parameter_sweep"),
                    metadata={"parameter": sweep.parameter, "value": value, "policy": sweep.policy.value},
                )
            )
        return tuple(scenarios)

    def generate_matrix(
        self,
        base_scenario: ScenarioDefinition,
        sweeps: tuple[SweepDefinition, ...],
    ) -> tuple[ScenarioDefinition, ...]:
        value_sets = [self.values_for(sweep) for sweep in sweeps]
        scenarios: list[ScenarioDefinition] = []
        for index, values in enumerate(product(*value_sets)):
            raw_overrides: dict[str, Any] = dict(base_scenario.parameter_overrides)
            metadata_values: dict[str, Any] = {}
            for sweep, value in zip(sweeps, values):
                raw_overrides[sweep.parameter] = value
                metadata_values[sweep.parameter] = value
            expanded = self.overrides.expand(raw_overrides)
            suffix = "-".join(f"{key}-{value}" for key, value in metadata_values.items())
            scenarios.append(
                ScenarioDefinition(
                    scenario_id=f"{base_scenario.scenario_id}-matrix-{index:03d}",
                    scenario_name=f"{base_scenario.scenario_name} matrix {suffix}",
                    description="Experiment matrix scenario",
                    parameter_overrides=expanded,
                    group="Experiment Matrix",
                    tags=(*base_scenario.tags, "experiment_matrix"),
                    metadata=metadata_values,
                )
            )
        return tuple(scenarios)

    def from_template(self, template_name: str, value: Any) -> ScenarioDefinition:
        templates: Mapping[str, tuple[str, str]] = {
            "increase_sorters": ("sorter_count", "Capacity Experiments"),
            "increase_robots": ("robot_count", "Travel Experiments"),
            "increase_gates": ("outbound_gate_count", "Truck Experiments"),
            "decrease_truck_cycle": ("truck_cycle_hours", "Truck Experiments"),
            "increase_buffer": ("buffer_capacity", "Buffer Experiments"),
            "reduce_packing_time": ("packing_time", "Capacity Experiments"),
            "increase_queue_capacity": ("queue_capacity", "Queue Experiments"),
        }
        if template_name not in templates:
            raise ValueError(f"unknown scenario template: {template_name}")
        parameter, group = templates[template_name]
        expanded = self.overrides.expand({parameter: value})
        return ScenarioDefinition(
            scenario_id=f"template-{template_name}-{value}",
            scenario_name=f"{template_name} {value}",
            description=f"Template scenario for {template_name}",
            parameter_overrides=expanded,
            group=group,
            tags=("scenario_template", template_name),
            metadata={"template": template_name, "parameter": parameter, "value": value},
        )

    def values_for(self, sweep: SweepDefinition) -> tuple[Any, ...]:
        if sweep.policy in {SweepPolicy.FIXED_VALUES, SweepPolicy.SCENARIO_SET}:
            return sweep.values
        if sweep.policy == SweepPolicy.INTEGER_RANGE:
            self._require_range(sweep)
            return tuple(range(int(sweep.start), int(sweep.stop) + 1, int(sweep.step or 1)))
        if sweep.policy in {SweepPolicy.LINEAR_RANGE, SweepPolicy.FLOATING_RANGE}:
            self._require_range(sweep)
            values: list[float] = []
            value = float(sweep.start)
            step = float(sweep.step or 1.0)
            stop = float(sweep.stop)
            while value <= stop + 1e-12:
                values.append(round(value, 10))
                value += step
            return tuple(values)
        if sweep.policy == SweepPolicy.PERCENTAGE_CHANGE:
            if sweep.baseline_value is None or sweep.percentage is None:
                raise ValueError("percentage sweep requires baseline_value and percentage")
            return (sweep.baseline_value * (1.0 - sweep.percentage), sweep.baseline_value, sweep.baseline_value * (1.0 + sweep.percentage))
        if sweep.policy == SweepPolicy.MULTIPLIER:
            if sweep.baseline_value is None:
                raise ValueError("multiplier sweep requires baseline_value")
            multipliers = sweep.values or (sweep.multiplier or 1.0,)
            return tuple(sweep.baseline_value * float(multiplier) for multiplier in multipliers)
        raise ValueError(f"unsupported sweep policy: {sweep.policy}")

    def logarithmic_values(self, parameter: str, start: float, stop: float, count: int) -> SweepDefinition:
        if start <= 0 or stop <= 0 or count <= 0:
            raise ValueError("logarithmic sweep requires positive start, stop and count")
        if count == 1:
            values = (start,)
        else:
            start_log = log10(start)
            stop_log = log10(stop)
            values = tuple(round(10 ** (start_log + index * (stop_log - start_log) / (count - 1)), 10) for index in range(count))
        return SweepDefinition(parameter=parameter, policy=SweepPolicy.FIXED_VALUES, values=values)

    def _require_range(self, sweep: SweepDefinition) -> None:
        if sweep.start is None or sweep.stop is None:
            raise ValueError("range sweep requires start and stop")
