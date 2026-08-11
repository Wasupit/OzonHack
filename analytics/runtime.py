"""Engineering analytics runtime orchestration."""

from __future__ import annotations

from analytics.aggregator import OperationalMetricsAggregator
from analytics.bottlenecks import BottleneckRuntime
from analytics.constraints import ConstraintRuntime
from analytics.heatmap import HeatmapRuntime
from analytics.kpi import KPIRuntime
from analytics.models import EngineeringAnalyticsResult
from analytics.recommendations import RecommendationRuntime
from analytics.report import AnalyticsReportRuntime
from analytics.root_cause import RootCauseRuntime
from analytics.scenario_comparison import ScenarioComparisonRuntime
from analytics.score import EngineeringScoreRuntime
from analytics.sensitivity import SensitivityRuntime
from analytics.statistics import StatisticalRuntime


class EngineeringAnalyticsRuntime:
    """Owns deterministic decision-support analytics for completed runs."""

    def __init__(self) -> None:
        self.statistics = StatisticalRuntime()
        self.aggregator = OperationalMetricsAggregator()
        self.kpis = KPIRuntime(self.statistics)
        self.constraints = ConstraintRuntime()
        self.bottlenecks = BottleneckRuntime()
        self.root_causes = RootCauseRuntime()
        self.recommendations = RecommendationRuntime()
        self.sensitivity = SensitivityRuntime()
        self.scenario_comparison = ScenarioComparisonRuntime()
        self.heatmaps = HeatmapRuntime()
        self.reports = AnalyticsReportRuntime()
        self.engineering_scores = EngineeringScoreRuntime()

    def analyze(self, runtime: object, warehouse_domain: object, timeline: object) -> EngineeringAnalyticsResult:
        data = self.aggregator.aggregate(runtime, warehouse_domain, timeline)
        kpis = self.kpis.compute(data)
        constraints = self.constraints.detect(data)
        bottlenecks = self.bottlenecks.detect(data, constraints)
        root_causes = self.root_causes.analyze(bottlenecks, constraints)
        recommendations = self.recommendations.generate(bottlenecks)
        sensitivity = self.sensitivity.analyze(warehouse_domain.configuration, bottlenecks, recommendations)
        scenario_comparison = self.scenario_comparison.compare(kpis, kpis)
        heatmaps = self.heatmaps.generate(data)
        scores = self.engineering_scores.score(constraints, kpis)
        report = self.reports.build(data, kpis, constraints, bottlenecks, root_causes, recommendations, scores)
        validation = self._validate(kpis, constraints, bottlenecks, recommendations, heatmaps)
        return EngineeringAnalyticsResult(
            kpis=kpis,
            constraints=constraints,
            bottlenecks=bottlenecks,
            root_causes=root_causes,
            recommendations=recommendations,
            sensitivity=sensitivity,
            scenario_comparison=scenario_comparison,
            heatmaps=heatmaps,
            engineering_scores=scores,
            report=report,
            validation=validation,
        )

    def _validate(
        self,
        kpis: dict[str, dict[str, object]],
        constraints: tuple[object, ...],
        bottlenecks: tuple[object, ...],
        recommendations: tuple[object, ...],
        heatmaps: tuple[object, ...],
    ) -> dict[str, object]:
        kpi_sources = all(any(window.get("source") for window in windows.values() if isinstance(window, dict)) for windows in kpis.values())
        recommendation_links = all(getattr(recommendation, "supporting_bottleneck") for recommendation in recommendations)
        bottleneck_links = all(getattr(bottleneck, "constraints") for bottleneck in bottlenecks)
        constraint_sources = all(getattr(constraint, "source_id") for constraint in constraints)
        return {
            "status": "passed" if all((kpi_sources, recommendation_links, bottleneck_links, constraint_sources, heatmaps)) else "failed",
            "kpi_sources": kpi_sources,
            "recommendations_reference_bottlenecks": recommendation_links,
            "bottlenecks_reference_constraints": bottleneck_links,
            "constraints_reference_sources": constraint_sources,
            "heatmap_count": len(heatmaps),
            "deterministic": True,
        }
