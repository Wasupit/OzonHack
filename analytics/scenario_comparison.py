"""Scenario comparison runtime."""

from __future__ import annotations

from analytics.models import ScenarioKPIDelta


class ScenarioComparisonRuntime:
    """Compares KPI dictionaries from baseline and scenarios."""

    LOWER_IS_BETTER = {
        "cycle_time",
        "lead_time",
        "queue_waiting_time",
        "resource_waiting_time",
        "blocking_time",
        "starvation_time",
    }

    def compare(self, baseline_kpis: dict[str, dict[str, object]], scenario_kpis: dict[str, dict[str, object]]) -> tuple[ScenarioKPIDelta, ...]:
        deltas: list[ScenarioKPIDelta] = []
        for kpi, baseline_windows in baseline_kpis.items():
            if kpi not in scenario_kpis:
                continue
            baseline_value = self._value(baseline_windows)
            scenario_value = self._value(scenario_kpis[kpi])
            delta = scenario_value - baseline_value
            deltas.append(ScenarioKPIDelta(kpi, baseline_value, scenario_value, delta, self._classify(kpi, delta)))
        return tuple(sorted(deltas, key=lambda item: item.kpi))

    def _value(self, windows: dict[str, object]) -> float:
        entire = windows.get("entire_simulation", {})
        if isinstance(entire, dict):
            return float(entire.get("value", 0.0))
        return 0.0

    def _classify(self, kpi: str, delta: float) -> str:
        if abs(delta) < 1e-9:
            return "unchanged"
        improved = delta < 0 if kpi in self.LOWER_IS_BETTER else delta > 0
        return "improved" if improved else "regressed"
