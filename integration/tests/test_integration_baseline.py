"""Focused P4.5 integration tests."""

from __future__ import annotations

import unittest

from integration.bootstrap import SimulationBootstrap
from integration.deadlock import DeadlockDetector
from integration.livelock import LivelockDetector
from integration.replay_validation import ReplayValidationRuntime
from integration.smoke import run_smoke_simulation
from integration.timeline import TimelineRuntime
from runtime.contracts import InvariantViolation
from warehouse.configuration import WarehouseConfiguration
from warehouse.buffers import WarehouseBufferName
from warehouse.events import InboundBatchArrived
from warehouse.operational.context import OperationTimelineRecord


class SimulationIntegrationBaselineTests(unittest.TestCase):
    def test_bootstrap_registers_runtime_domain_and_first_event(self) -> None:
        engine = SimulationBootstrap().build()
        config = engine.warehouse_domain.configuration
        baseline = WarehouseConfiguration.baseline()

        self.assertEqual(config, baseline)
        self.assertEqual(engine.scenario_name, "Baseline_100k")
        self.assertEqual(len(engine.warehouse_domain.state.destinations), config.destination_count)
        self.assertEqual(len(engine.warehouse_domain.state.outbound_gates), config.outbound_gate_count)
        self.assertGreaterEqual(len(engine.runtime.queues.queues()), 8)
        self.assertGreaterEqual(len(engine.runtime.resources.resources()), config.outbound_gate_count)
        self.assertTrue(engine.runtime.event_registry.has(InboundBatchArrived.EVENT_TYPE))
        self.assertEqual(engine.runtime.scheduler.pending_count(), 1)

    def test_smoke_simulation_completes_full_operational_path(self) -> None:
        engine = SimulationBootstrap().build()
        result = engine.run(max_events=20000)
        report = result.report.to_dict()

        self.assertTrue(result.completed)
        self.assertTrue(report["execution_completed"])
        self.assertEqual(report["validation_status"], "passed")
        self.assertEqual(report["flow"]["items_created"], 2 * 20 * 27)
        self.assertEqual(report["flow"]["items_created"], report["flow"]["items_completed"])
        self.assertGreater(report["flow"]["trucks_completed"], 0)
        output_kty_count = sum(
            1
            for kty in engine.warehouse_domain.state.ktys.values()
            if "closure_reason" in kty.attributes
        )
        config = engine.warehouse_domain.configuration
        expected_outbound_pallets = (
            output_kty_count + config.kty_per_pallet - 1
        ) // config.kty_per_pallet
        self.assertEqual(len(engine.warehouse_domain.state.outbound_pallets), expected_outbound_pallets)
        self.assertEqual(len(engine.warehouse_domain.state.trucks), 1)
        self.assertEqual(engine.warehouse_domain.buffers.occupancy(WarehouseBufferName.OUTBOUND), 0)
        self.assertEqual(engine.runtime.scheduler.pending_count(), 0)
        self.assertEqual(len(engine.runtime.reservations.active_reservations()), 0)
        self.assertEqual(len(engine.timeline.entries), engine.runtime.clock.event_counter)
        self.assertGreater(result.report.virtual_time, 0.0)
        self.assertGreater(len(engine.timeline.operational_entries), 0)
        self.assertIn("operational_resources", report["flow"])
        self.assertGreaterEqual(engine.runtime.metrics.counters["events_scheduled"], report["events_executed"])

    def test_smoke_entry_point_returns_completed_result(self) -> None:
        result = run_smoke_simulation()

        self.assertTrue(result.completed)
        self.assertGreater(result.report.events_executed, 0)
        self.assertEqual(result.report.flow["validation_status"], "passed")

    def test_replay_validation_produces_identical_timeline(self) -> None:
        replay = ReplayValidationRuntime(SimulationBootstrap()).validate(max_events=20000)

        self.assertTrue(replay.matching)
        self.assertEqual(replay.left.timeline_signatures, replay.right.timeline_signatures)
        self.assertEqual(replay.left.report.events_executed, replay.right.report.events_executed)

    def test_warmup_runtime_tracks_metric_baseline(self) -> None:
        engine = SimulationBootstrap(configuration_overrides={"warmup_enabled": True, "warmup_event_count": 5}).build()
        result = engine.run(max_events=20000)
        warmup = result.report.health["warmup"]

        self.assertTrue(warmup["enabled"])
        self.assertTrue(warmup["completed"])
        self.assertGreaterEqual(warmup["completed_event_counter"], 5)
        self.assertIn("events_executed", result.report.health["active_metric_counters"])

    def test_explicit_truck_cycle_scenario_override_executes(self) -> None:
        engine = SimulationBootstrap(
            inbound_pallets=1,
            configuration_overrides={"truck_cycle_hours": 1.8},
        ).build()

        result = engine.run(max_events=20000)

        self.assertTrue(result.completed)
        self.assertEqual(engine.warehouse_domain.configuration.truck_cycle_hours, 1.8)

    def test_exception_only_flow_completes_at_explicit_boundary(self) -> None:
        engine = SimulationBootstrap(
            inbound_pallets=1,
            configuration_overrides={"barcode_failure_probability": 1.0},
        ).build()

        result = engine.run(max_events=20000)
        kpis = result.report.analytics["kpis"]

        self.assertTrue(result.completed)
        self.assertEqual(kpis["completed_items"]["entire_simulation"]["value"], 0.0)
        self.assertEqual(kpis["exception_items_completed"]["entire_simulation"]["value"], 540.0)
        self.assertEqual(len(engine.warehouse_domain.state.trucks), 0)

    def test_barcode_failure_return_rejoins_sortable_flow(self) -> None:
        engine = SimulationBootstrap(
            inbound_pallets=1,
            configuration_overrides={
                "barcode_failure_probability": 1.0,
                "exception_return_probability": 1.0,
            },
        ).build()

        result = engine.run(max_events=30000)
        kpis = result.report.analytics["kpis"]

        self.assertTrue(result.completed)
        self.assertEqual(kpis["completed_items"]["entire_simulation"]["value"], 540.0)
        self.assertEqual(kpis["exception_items_completed"]["entire_simulation"]["value"], 0.0)
        self.assertGreater(len(engine.warehouse_domain.state.trucks), 0)

    def test_output_kty_are_destination_pure_and_conserved(self) -> None:
        engine = SimulationBootstrap(inbound_pallets=1).build()

        result = engine.run(max_events=30000)
        output_kty = [
            kty
            for kty in engine.warehouse_domain.state.ktys.values()
            if "closure_reason" in kty.attributes
        ]

        self.assertTrue(result.completed)
        self.assertGreater(len(output_kty), 0)
        self.assertEqual(
            sum(int(kty.attributes["fill_count"]) for kty in output_kty),
            result.report.flow["items_created"],
        )
        for kty in output_kty:
            route = engine.warehouse_domain.state.routes[str(kty.attributes["route_id"])]
            self.assertEqual(route.attributes["destination_id"], kty.attributes["destination_id"])
            self.assertIn(
                kty.attributes["closure_reason"],
                {"full", "timeout_partial", "end_of_run_partial"},
            )

    def test_timeline_filtering_and_debug_runtime_are_available(self) -> None:
        engine = SimulationBootstrap().build()
        engine.run(max_events=20000)
        first_entry = engine.timeline.entries[0]

        self.assertEqual(first_entry.event_type, InboundBatchArrived.EVENT_TYPE)
        self.assertGreater(len(engine.timeline.event_history("TruckDeparted")), 0)
        self.assertGreater(len(engine.debug.current_entities()), 0)
        self.assertEqual(engine.debug.active_reservations(), ())
        self.assertEqual(engine.debug.current_clock()["event_counter"], engine.runtime.clock.event_counter)

    def test_operational_timeline_inserts_late_records_in_stable_order(self) -> None:
        timeline = TimelineRuntime()
        timeline.record_operation(OperationTimelineRecord(2.0, "op-b", "sorting", "finished"))
        timeline.record_operation(OperationTimelineRecord(1.0, "op-a", "sorting", "started"))
        timeline.record_operation(OperationTimelineRecord(2.0, "op-a", "sorting", "finished"))

        keys = tuple(
            (entry.simulation_time, entry.operation_id, entry.phase)
            for entry in timeline.operational_entries
        )
        self.assertEqual(keys, tuple(sorted(keys)))

    def test_engine_reset_recreates_baseline_start(self) -> None:
        engine = SimulationBootstrap().build()
        engine.step()
        self.assertGreater(engine.runtime.clock.event_counter, 0)

        engine.reset()

        self.assertEqual(engine.runtime.clock.event_counter, 0)
        self.assertEqual(engine.timeline.entries, ())
        self.assertEqual(engine.runtime.scheduler.pending_count(), 1)

    def test_deadlock_detector_fails_without_pending_events_before_completion(self) -> None:
        engine = SimulationBootstrap().build()
        engine.runtime.scheduler.clear()
        detector = DeadlockDetector()

        with self.assertRaises(InvariantViolation):
            detector.check_before_step(engine.runtime, engine.warehouse_domain, completion_reached=False)

    def test_livelock_detector_fails_repeated_state_signature(self) -> None:
        engine = SimulationBootstrap().build()
        detector = LivelockDetector(repeat_window=2)

        detector.check(engine.runtime, engine.warehouse_domain, max_events=100)
        with self.assertRaises(InvariantViolation):
            detector.check(engine.runtime, engine.warehouse_domain, max_events=100)

    def test_livelock_detector_recognizes_entity_progress_at_same_time(self) -> None:
        engine = SimulationBootstrap().build()
        detector = LivelockDetector(repeat_window=2)
        gate_id = next(iter(engine.warehouse_domain.state.outbound_gates))

        detector.check(engine.runtime, engine.warehouse_domain, max_events=100)
        engine.warehouse_domain.state.update_entity_attributes(gate_id, audit_progress=True)
        detector.check(engine.runtime, engine.warehouse_domain, max_events=100)


if __name__ == "__main__":
    unittest.main()
