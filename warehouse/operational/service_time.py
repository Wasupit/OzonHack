"""Configurable deterministic service-time sampling."""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from runtime.random import SimulationRandom


class DistributionModel(StrEnum):
    DETERMINISTIC = "deterministic"
    CONSTANT = "constant"
    UNIFORM = "uniform"
    NORMAL = "normal"
    LOGNORMAL = "lognormal"
    TRIANGULAR = "triangular"
    EXPONENTIAL = "exponential"
    EMPIRICAL = "empirical"


@dataclass(frozen=True, slots=True)
class TimeDistributionSpec:
    model: DistributionModel
    value: float
    minimum: float = 0.0
    maximum: float = 0.0
    mean: float | None = None
    stddev: float | None = None
    mode: float | None = None
    empirical_values: tuple[float, ...] = ()
    stream_name: str = "event"

    def __post_init__(self) -> None:
        if self.value < 0 or self.minimum < 0 or self.maximum < 0:
            raise ValueError("time distribution values must be non-negative")
        if self.maximum and self.maximum < self.minimum:
            raise ValueError("time distribution maximum must be >= minimum")
        if self.empirical_values and any(value < 0 for value in self.empirical_values):
            raise ValueError("empirical time values must be non-negative")


class ServiceTimeRuntime:
    """Samples operation service durations using SimulationRandom streams."""

    def __init__(self, random_runtime: SimulationRandom) -> None:
        self.random = random_runtime

    def sample(self, spec: TimeDistributionSpec) -> float:
        model = spec.model
        if model in {DistributionModel.DETERMINISTIC, DistributionModel.CONSTANT}:
            return self._clip(spec.value, spec)
        if model == DistributionModel.UNIFORM:
            return self.random.uniform(spec.minimum, spec.maximum, spec.stream_name)
        if model == DistributionModel.NORMAL:
            mean = spec.mean if spec.mean is not None else spec.value
            stddev = spec.stddev if spec.stddev is not None else max(spec.value * 0.10, 0.000001)
            return self._clip(self.random.stream(spec.stream_name).normalvariate(mean, stddev), spec)
        if model == DistributionModel.LOGNORMAL:
            mean = spec.mean if spec.mean is not None else max(spec.value, 0.000001)
            stddev = spec.stddev if spec.stddev is not None else max(mean * 0.20, 0.000001)
            sigma = math.sqrt(math.log(1 + (stddev / mean) ** 2))
            mu = math.log(mean) - sigma * sigma / 2
            return self._clip(self.random.stream(spec.stream_name).lognormvariate(mu, sigma), spec)
        if model == DistributionModel.TRIANGULAR:
            mode = spec.mode if spec.mode is not None else spec.value
            return self._clip(self.random.stream(spec.stream_name).triangular(spec.minimum, spec.maximum, mode), spec)
        if model == DistributionModel.EXPONENTIAL:
            mean = spec.mean if spec.mean is not None else max(spec.value, 0.000001)
            return self._clip(self.random.stream(spec.stream_name).expovariate(1.0 / mean), spec)
        if model == DistributionModel.EMPIRICAL:
            if not spec.empirical_values:
                return self._clip(spec.value, spec)
            return self._clip(float(self.random.choice(spec.empirical_values, spec.stream_name)), spec)
        raise ValueError(f"unsupported distribution model: {model}")

    def from_config(self, config: object, operation_type: str, value_field: str, *, stream_name: str = "event") -> TimeDistributionSpec:
        override = self._override_for(getattr(config, "operation_service_time_overrides"), operation_type)
        model = DistributionModel(str(override.get("model", getattr(config, "service_time_distribution"))))
        value = float(override.get("value", getattr(config, value_field)))
        minimum = float(override.get("minimum", getattr(config, "service_time_min_hours")))
        maximum = float(override.get("maximum", max(getattr(config, "service_time_max_hours"), value)))
        return TimeDistributionSpec(
            model=model,
            value=value,
            minimum=minimum,
            maximum=maximum,
            mean=self._optional_float(override.get("mean")),
            stddev=self._optional_float(override.get("stddev")),
            mode=self._optional_float(override.get("mode")),
            empirical_values=tuple(float(item) for item in override.get("empirical_values", ())),
            stream_name=stream_name,
        )

    def _clip(self, value: float, spec: TimeDistributionSpec) -> float:
        upper = spec.maximum if spec.maximum else max(value, spec.minimum)
        return max(spec.minimum, min(upper, value))

    def _override_for(self, overrides: object, operation_type: str) -> dict[str, Any]:
        if not isinstance(overrides, dict):
            overrides = dict(overrides)
        value = overrides.get(operation_type, {})
        if not isinstance(value, dict):
            return {}
        return dict(value)

    def _optional_float(self, value: object) -> float | None:
        return None if value is None else float(value)
