"""Operational travel-time runtime without path planning."""

from __future__ import annotations

from warehouse.operational.service_time import DistributionModel, ServiceTimeRuntime, TimeDistributionSpec


class TravelRuntime:
    """Samples conveyor, robot and manual transport durations."""

    def __init__(self, service_time_runtime: ServiceTimeRuntime) -> None:
        self.service_time_runtime = service_time_runtime

    def sample(self, spec: TimeDistributionSpec) -> float:
        return self.service_time_runtime.sample(spec)

    def from_config(self, config: object, operation_type: str, value_field: str, *, stream_name: str = "event") -> TimeDistributionSpec:
        overrides = getattr(config, "operation_travel_time_overrides")
        if not isinstance(overrides, dict):
            overrides = dict(overrides)
        override = overrides.get(operation_type, {})
        if not isinstance(override, dict):
            override = {}
        model = DistributionModel(str(override.get("model", getattr(config, "travel_time_distribution"))))
        value = float(override.get("value", getattr(config, value_field)))
        minimum = float(override.get("minimum", getattr(config, "travel_time_min_hours")))
        maximum = float(override.get("maximum", max(getattr(config, "travel_time_max_hours"), value)))
        return TimeDistributionSpec(
            model=model,
            value=value,
            minimum=minimum,
            maximum=maximum,
            empirical_values=tuple(float(item) for item in override.get("empirical_values", ())),
            stream_name=stream_name,
        )
