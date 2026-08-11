"""Focused web API validation tests."""

from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from web_api.app import create_app


class WebApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(create_app())
        response = cls.client.post(
            "/api/simulation/smoke/run",
            json={"inbound_pallets": 1, "seed": 20260707, "max_events": 20000},
        )
        cls.assert_status(response, 200)
        cls.smoke = response.json()

    @staticmethod
    def assert_status(response: object, expected: int) -> None:
        if response.status_code != expected:
            raise AssertionError(f"expected {expected}, got {response.status_code}: {response.text}")

    def test_health_and_frontend_index(self) -> None:
        health = self.client.get("/health")
        index = self.client.get("/")

        self.assert_status(health, 200)
        self.assertEqual(health.json()["status"], "ok")
        self.assertEqual(health.json()["runtime"], "acceptance_baseline")
        self.assert_status(index, 200)
        self.assertIn("Цифровой двойник сортировочного центра Ozon", index.text)
        self.assertIn("Режим презентации", index.text)
        self.assertIn("playbackViewport", index.text)

    def test_baseline_configuration_endpoint(self) -> None:
        response = self.client.get("/api/config/baseline")
        payload = response.json()

        self.assert_status(response, 200)
        self.assertEqual(payload["items_per_hour"], 100000.0)
        self.assertEqual(payload["destination_count"], 400)
        self.assertEqual(payload["outbound_gate_count"], 24)

    def test_layout_schema_endpoint(self) -> None:
        response = self.client.get("/api/layout/schema")
        payload = response.json()

        self.assert_status(response, 200)
        self.assertEqual(payload["layout_id"], "variant_e_hybrid_sorter_cluster")
        self.assertEqual(len(payload["gates"]), 24)
        self.assertGreaterEqual(len(payload["zones"]), 30)
        self.assertGreater(len(payload["connections"]), 0)

    def test_smoke_run_and_result_endpoints(self) -> None:
        run_id = self.smoke["run_id"]
        result = self.client.get(f"/api/results/{run_id}")
        analytics = self.client.get(f"/api/results/{run_id}/analytics")
        timeline = self.client.get(f"/api/results/{run_id}/timeline")
        heatmaps = self.client.get(f"/api/results/{run_id}/heatmaps")
        calibration = self.client.get(f"/api/results/{run_id}/calibration")

        self.assertEqual(self.smoke["status"], "completed")
        self.assertGreater(self.smoke["summary"]["items_completed"], 0)
        self.assertEqual(self.smoke["summary"]["truck_equivalents_required"], 1.0)
        self.assertEqual(self.smoke["summary"]["truck_dispatch_events"], 1.0)
        self.assertEqual(self.smoke["summary"]["truck_capacity_equivalents"], 0.125)
        self.assertTrue(self.smoke["summary"]["replay_valid"])
        self.assertEqual(self.smoke["summary"]["acceptance"]["status"], "accepted")
        self.assert_status(result, 200)
        self.assert_status(analytics, 200)
        self.assert_status(timeline, 200)
        self.assert_status(heatmaps, 200)
        self.assert_status(calibration, 200)
        self.assertIn("kpis", analytics.json())
        self.assertGreater(len(timeline.json()["events"]), 0)
        self.assertGreater(len(timeline.json()["operations"]), 0)
        self.assertGreater(len(heatmaps.json()), 0)
        self.assertIn("parameter_summary", calibration.json())

    def test_experiment_endpoint(self) -> None:
        response = self.client.post(
            "/api/experiments/run",
            json={
                "inbound_pallets": 1,
                "seed": 20260707,
                "max_events": 20000,
                "scenario_ids": ["baseline", "more_sorters"],
            },
        )
        payload = response.json()

        self.assert_status(response, 200)
        self.assertEqual(payload["status"], "completed")
        self.assertEqual(payload["summary"]["scenario_count"], 2)
        self.assertIn("results", payload["exports"])

    def test_sweep_endpoint(self) -> None:
        response = self.client.post(
            "/api/experiments/sweep",
            json={
                "inbound_pallets": 1,
                "seed": 20260707,
                "max_events": 20000,
                "parameter": "sorter_count",
                "values": [10, 11],
            },
        )
        payload = response.json()

        self.assert_status(response, 200)
        self.assertEqual(payload["status"], "completed")
        self.assertEqual(payload["summary"]["parameter"], "sorter_count")
        self.assertGreaterEqual(payload["summary"]["scenario_count"], 2)

    def test_optimization_endpoint(self) -> None:
        response = self.client.post(
            "/api/optimization/run",
            json={"max_candidates": 5, "max_evaluations": 4, "inbound_pallets": 1, "max_events": 20000},
        )
        payload = response.json()

        self.assert_status(response, 200)
        self.assertEqual(payload["status"], "completed")
        self.assertTrue(payload["optimization_result"]["ranking"])
        self.assertEqual(payload["summary"]["candidate_count"], 4)
        configurations = [
            result["experiment_result"]["configuration"]
            for result in payload["optimization_result"]["candidate_results"]
        ]
        self.assertGreater(len({configuration["sorter_count"] for configuration in configurations}), 1)
        self.assertGreater(len({configuration["default_buffer_capacity"] for configuration in configurations}), 1)
        self.assertIn("best_candidate", payload["summary"])

    def test_validation_endpoint(self) -> None:
        response = self.client.post(
            "/api/validation/run",
            json={"run_id": self.smoke["run_id"], "inbound_pallets": 1, "seed": 20260707, "max_events": 20000},
        )
        payload = response.json()

        self.assert_status(response, 200)
        self.assertEqual(payload["status"], "completed")
        self.assertEqual(payload["summary"]["validated_run_id"], self.smoke["run_id"])
        self.assertEqual(payload["summary"]["acceptance"]["status"], "accepted")
        self.assertIn("parameter_summary", payload["calibration_report"])

    def test_export_endpoints(self) -> None:
        run_id = self.smoke["run_id"]
        json_export = self.client.get(f"/api/results/{run_id}/export/json")
        csv_export = self.client.get(f"/api/results/{run_id}/export/csv")

        self.assert_status(json_export, 200)
        self.assert_status(csv_export, 200)
        self.assertEqual(json_export.json()["run_id"], run_id)
        self.assertIn("run_id,kpi,value,unit", csv_export.text)

    def test_unknown_run_returns_structured_error(self) -> None:
        response = self.client.get("/api/results/missing-run")

        self.assert_status(response, 404)
        self.assertEqual(response.json()["detail"]["error"], "run_not_found")

    def test_unknown_experiment_scenario_returns_structured_error(self) -> None:
        response = self.client.post(
            "/api/experiments/run",
            json={
                "inbound_pallets": 1,
                "seed": 20260707,
                "max_events": 20000,
                "scenario_ids": ["baseline", "does_not_exist"],
            },
        )

        self.assert_status(response, 422)
        payload = response.json()["error"]
        self.assertEqual(payload["code"], "invalid_request")
        self.assertIn("does_not_exist", payload["message"])


if __name__ == "__main__":
    unittest.main()
