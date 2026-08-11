"""Focused P8 experiment platform validation."""

from __future__ import annotations

import json
import unittest

from experiments import (
    ExperimentDefinition,
    ExperimentPlatformRuntime,
    ExperimentStatus,
    ParameterOverrideRuntime,
    ParameterSweepRuntime,
    ScenarioDefinition,
    SeedPolicy,
    SeedRuntime,
    SweepDefinition,
    SweepPolicy,
)
from experiments.manager import ExperimentManager


class ExperimentPlatformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.platform = ExperimentPlatformRuntime()
        baseline = ScenarioDefinition("baseline", "Baseline", group="Baseline")
        extra_operator = ScenarioDefinition(
            "extra-operator",
            "Extra Operator",
            parameter_overrides={"operator_count": 21},
            group="Capacity Experiments",
        )
        definition = ExperimentDefinition(
            experiment_id="p8-smoke",
            experiment_name="P8 Smoke",
            description="Small deterministic experiment execution",
            baseline=baseline,
            scenarios=(extra_operator,),
            replication_count=1,
            seed_policy=SeedPolicy.SEQUENTIAL,
            base_seed=20260707,
            termination_criteria={"max_events": 20000, "inbound_pallets": 1},
        )
        cls.platform.register_experiment(definition)
        cls.results = cls.platform.run_experiment("p8-smoke")

    def test_experiment_registration_and_status(self) -> None:
        entry = self.platform.manager.registry.get("p8-smoke")

        self.assertEqual(entry.status, ExperimentStatus.COMPLETED)
        self.assertEqual(entry.definition.experiment_name, "P8 Smoke")

    def test_scenario_registration(self) -> None:
        manager = ExperimentManager()
        definition = manager.create_experiment("registry-test", "Registry Test")
        manager.register_experiment(definition)
        updated = manager.register_scenario("registry-test", ScenarioDefinition("robot-plus", "Robot Plus", {"robot_count": 1}))

        self.assertEqual(len(updated.scenarios), 1)
        self.assertEqual(updated.scenarios[0].scenario_id, "robot-plus")

    def test_configuration_overrides_expand_aliases(self) -> None:
        overrides = ParameterOverrideRuntime().expand(
            {
                "buffer_capacity": 12,
                "queue_capacity": 7,
                "travel_time": 0.004,
                "kty_reuse": 0.75,
            }
        )

        self.assertEqual(overrides["inbound_buffer_capacity"], 12)
        self.assertEqual(overrides["operation_queue_capacity"], 7)
        self.assertEqual(overrides["manual_transport_time_hours"], 0.004)
        self.assertAlmostEqual(overrides["kty_damage_ratio"], 0.25)

    def test_parameter_sweep_generation_and_matrix(self) -> None:
        sweeps = ParameterSweepRuntime()
        base = ScenarioDefinition("base", "Base")
        generated = sweeps.generate(base, SweepDefinition("sorter_count", SweepPolicy.INTEGER_RANGE, start=8, stop=10, step=1))
        matrix = sweeps.generate_matrix(
            base,
            (
                SweepDefinition("sorter_count", SweepPolicy.FIXED_VALUES, values=(8, 10)),
                SweepDefinition("truck_cycle_hours", SweepPolicy.FIXED_VALUES, values=(2.0, 1.8)),
            ),
        )

        self.assertEqual(len(generated), 3)
        self.assertEqual(len(matrix), 4)
        self.assertTrue(all("sorter_count" in scenario.parameter_overrides for scenario in generated))

    def test_replication_execution_and_experiment_isolation(self) -> None:
        self.assertEqual(len(self.results), 2)
        self.assertEqual({result.status for result in self.results}, {ExperimentStatus.COMPLETED})
        self.assertEqual({result.scenario_id for result in self.results}, {"baseline", "extra-operator"})
        self.assertNotEqual(self.results[0].configuration["operator_count"], self.results[1].configuration["operator_count"])
        self.assertTrue(all(result.timeline_summary.event_count > 0 for result in self.results))

    def test_analytics_and_engineering_score_are_collected(self) -> None:
        for result in self.results:
            self.assertIn("kpis", result.analytics)
            self.assertIn("engineering_scores", result.analytics)
            self.assertGreater(result.engineering_score, 0.0)
            self.assertEqual(result.validation["validation_status"], "passed")

    def test_comparison_and_ranking(self) -> None:
        baseline = self.results[0]
        scenarios = self.results[1:]
        comparisons = self.platform.compare_results(baseline, scenarios)
        rankings = self.platform.rank_results(self.results)

        self.assertGreater(len(comparisons), 0)
        self.assertTrue(all(comparison.explanation for comparison in comparisons))
        self.assertEqual(rankings[0].rank, 1)
        self.assertEqual(len(rankings), len(self.results))

    def test_export_json_csv_and_objects(self) -> None:
        exported_json = self.platform.export_results("p8-smoke", format="json")
        exported_csv = self.platform.export_results("p8-smoke", format="csv")
        exported_objects = self.platform.export_results("p8-smoke", format="objects")

        self.assertEqual(json.loads(exported_json)["definition"]["experiment_id"], "p8-smoke")
        self.assertIn("engineering_score", exported_csv)
        self.assertEqual(exported_objects["definition"]["experiment_id"], "p8-smoke")

    def test_seed_runtime_is_deterministic(self) -> None:
        definition = self.platform.manager.load_experiment("p8-smoke")
        scenario = definition.baseline
        seeds = SeedRuntime()

        self.assertEqual(seeds.seed_for(definition, scenario, 0), seeds.seed_for(definition, scenario, 0))
        self.assertNotEqual(seeds.seed_for(definition, scenario, 0), seeds.seed_for(definition, scenario, 1))

    def test_validation_rejects_invalid_override(self) -> None:
        bad = ExperimentDefinition(
            experiment_id="bad",
            experiment_name="Bad",
            description="Invalid",
            baseline=ScenarioDefinition("baseline", "Baseline", parameter_overrides={"unknown_parameter": 1}),
        )

        with self.assertRaises(ValueError):
            self.platform.manager.validate_experiment(bad)

    def test_experiment_report_contains_required_sections(self) -> None:
        report = self.platform.manager.experiment_report("p8-smoke")

        self.assertIsNotNone(report)
        data = report.to_dict()
        for section in (
            "experiment_summary",
            "scenario_summary",
            "configuration_summary",
            "execution_summary",
            "analytics_summary",
            "engineering_summary",
            "constraint_summary",
            "bottleneck_summary",
            "recommendation_summary",
            "validation_summary",
            "ranking_summary",
        ):
            self.assertIn(section, data)


if __name__ == "__main__":
    unittest.main()
