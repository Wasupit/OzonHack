"""Focused P7 analytics tests."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from analytics import ScenarioComparisonRuntime, SensitivityRuntime
from analytics.aggregator import AggregatedAnalyticsData
from analytics.kpi import KPIRuntime
from integration.bootstrap import SimulationBootstrap


class EngineeringAnalyticsRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = SimulationBootstrap().build()
        cls.result = cls.engine.run(max_events=20000)
        cls.analytics = cls.result.report.analytics

    def test_kpi_runtime_calculates_required_windows(self) -> None:
        kpis = self.analytics["kpis"]

        self.assertIn("items_per_hour", kpis)
        self.assertIn("queue_waiting_time", kpis)
        self.assertIn("sorter_utilization", kpis)
        self.assertIn("truck_fill_percent", kpis)
        for window in ("1_minute", "5_minutes", "15_minutes", "30_minutes", "1_hour", "12_hours", "24_hours", "entire_simulation"):
            self.assertIn(window, kpis["items_per_hour"])
        self.assertEqual(set(kpis["truck_fill_percent"]), {"entire_simulation"})
        self.assertEqual(kpis["items_per_hour"]["1_hour"]["source"], "metrics.processed_items")
        self.assertGreater(kpis["completed_items"]["entire_simulation"]["value"], 0.0)

    def test_empty_window_does_not_reuse_full_run_value(self) -> None:
        data = AggregatedAnalyticsData(
            duration_hours=2.0,
            counters={},
            metric_series={
                "operation_duration": (
                    SimpleNamespace(value=0.5, simulation_time=0.5),
                ),
            },
            queues={},
            resources={},
            warehouse_counts={},
            destination_loads={},
        )

        windows = KPIRuntime()._windowed(
            "cycle_time",
            0.5,
            "hours",
            "metrics.operation_duration",
            (0.5,),
            data,
        )

        self.assertEqual(windows["1_minute"]["value"], 0.0)
        self.assertEqual(windows["1_minute"]["summary"]["count"], 0)
        self.assertEqual(windows["12_hours"]["value"], 0.5)

    def test_counter_windows_use_timestamped_deltas(self) -> None:
        data = AggregatedAnalyticsData(
            duration_hours=2.0,
            counters={},
            metric_series={
                "processed_items": (
                    SimpleNamespace(value=100.0, simulation_time=0.5),
                    SimpleNamespace(value=30.0, simulation_time=1.5),
                ),
            },
            queues={},
            resources={},
            warehouse_counts={},
            destination_loads={},
        )
        runtime = KPIRuntime()

        throughput = runtime._windowed(
            "items_per_hour",
            65.0,
            "items/hour",
            "warehouse_state",
            (65.0,),
            data,
        )
        completed = runtime._windowed(
            "completed_items",
            130.0,
            "items",
            "warehouse_state",
            (130.0,),
            data,
        )

        self.assertEqual(throughput["1_hour"]["value"], 30.0)
        self.assertEqual(throughput["12_hours"]["value"], 65.0)
        self.assertEqual(completed["1_hour"]["value"], 30.0)
        self.assertEqual(completed["12_hours"]["value"], 130.0)

    def test_constraint_detection_references_sources(self) -> None:
        constraints = self.analytics["constraints"]

        self.assertGreater(len(constraints), 0)
        self.assertTrue(all(constraint["source_id"] for constraint in constraints))
        self.assertTrue(all(constraint["affected_kpi"] for constraint in constraints))

    def test_bottleneck_ranking_and_root_cause_tree(self) -> None:
        bottlenecks = self.analytics["bottlenecks"]
        root_causes = self.analytics["root_causes"]

        self.assertGreater(len(bottlenecks), 0)
        self.assertEqual([item["rank"] for item in bottlenecks], sorted(item["rank"] for item in bottlenecks))
        self.assertGreaterEqual(root_causes[0]["propagation_depth"], 2)
        self.assertEqual(root_causes[0]["bottleneck_id"], bottlenecks[0]["bottleneck_id"])

    def test_recommendations_reference_bottlenecks(self) -> None:
        bottleneck_ids = {bottleneck["bottleneck_id"] for bottleneck in self.analytics["bottlenecks"]}
        recommendations = self.analytics["recommendations"]

        self.assertGreater(len(recommendations), 0)
        self.assertTrue(all(recommendation["supporting_bottleneck"] in bottleneck_ids for recommendation in recommendations))
        self.assertTrue(all(recommendation["expected_benefit"] for recommendation in recommendations))

    def test_sensitivity_runtime_supports_required_parameters(self) -> None:
        sensitivity = self.analytics["sensitivity"]
        parameters = {item["parameter"] for item in sensitivity}

        self.assertIn("sorter_count", parameters)
        self.assertIn("truck_cycle_hours", parameters)
        self.assertIn("barcode_failure_probability", parameters)
        self.assertGreaterEqual(len(parameters), 20)

    def test_scenario_comparison_classifies_kpi_delta(self) -> None:
        comparison = ScenarioComparisonRuntime().compare(
            {"items_per_hour": {"entire_simulation": {"value": 100.0}}},
            {"items_per_hour": {"entire_simulation": {"value": 120.0}}},
        )

        self.assertEqual(comparison[0].classification, "improved")

    def test_heatmap_and_report_sections_are_machine_readable(self) -> None:
        heatmap_types = {heatmap["heatmap_type"] for heatmap in self.analytics["heatmaps"]}
        report = self.analytics["report"]

        self.assertIn("queue", heatmap_types)
        self.assertIn("buffer", heatmap_types)
        self.assertIn("sorter", heatmap_types)
        self.assertIn("destination", heatmap_types)
        for section in (
            "simulation_summary",
            "operational_summary",
            "resource_summary",
            "queue_summary",
            "buffer_summary",
            "truck_summary",
            "destination_summary",
            "bottleneck_summary",
            "constraint_summary",
            "recommendation_summary",
            "validation_summary",
            "simulation_integrity",
        ):
            self.assertIn(section, report)

    def test_engineering_score_and_validation_status(self) -> None:
        scores = self.analytics["engineering_scores"]
        validation = self.analytics["validation"]

        self.assertGreater(len(scores), 0)
        self.assertTrue(all(0.0 <= score["score"] <= 100.0 for score in scores))
        self.assertEqual(validation["status"], "passed")
        self.assertTrue(validation["deterministic"])

    def test_sensitivity_delta_api(self) -> None:
        result = SensitivityRuntime().compare_parameter_delta(
            "sorter_count",
            10.0,
            12.0,
            100000.0,
            106000.0,
            affected_kpi="items_per_hour",
        )

        self.assertEqual(result.parameter, "sorter_count")
        self.assertEqual(result.improvement, 6000.0)
        self.assertGreater(result.sensitivity_score, 0.0)

    def test_analytics_are_deterministic_for_same_seed(self) -> None:
        second = SimulationBootstrap().build().run(max_events=20000)

        self.assertEqual(self.analytics, second.report.analytics)


if __name__ == "__main__":
    unittest.main()
