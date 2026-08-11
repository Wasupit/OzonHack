"""Operational execution runtime tests for P5."""

from __future__ import annotations

import unittest

from runtime import SimulationRuntime
from runtime.contracts import InvariantViolation
from runtime.resources import ResourceState
from warehouse import ItemAssigned, WarehouseConfiguration, WarehouseDomain
from warehouse.buffers import WarehouseBufferName
from warehouse.lifecycle import ItemState
from warehouse.operational import FailureType, OperationState, OperationType


class OperationalRuntimeTests(unittest.TestCase):
    def _domain(self, overrides: dict[str, object] | None = None) -> WarehouseDomain:
        base = {
            "kty_reuse_ratio": 1.0,
            "kty_damage_ratio": 0.0,
            "nonsort_probability": 0.0,
            "barcode_failure_probability": 0.0,
        }
        base.update(overrides or {})
        domain = WarehouseDomain(SimulationRuntime(seed=123), WarehouseConfiguration.from_overrides(base))
        domain.initialize_static_domain()
        domain.register_mandatory_processes()
        return domain

    def _assigned_batch(self, domain: WarehouseDomain) -> str:
        batch = domain.state.add_batch(domain.entity_factory.create_item_batch(27))
        domain.state.update_batch_state(batch.batch_id, ItemState.SCANNED.value)
        domain.state.update_batch_state(batch.batch_id, ItemState.SORTABLE.value)
        domain.state.update_batch_state(batch.batch_id, ItemState.ASSIGNED.value)
        domain.state.update_batch_attributes(
            batch.batch_id,
            sorted_quantity=0,
            packed_quantity=0,
            sealed_quantity=0,
        )
        return batch.batch_id

    def _assignment_payload(self, batch_id: str) -> dict[str, object]:
        return {
            "batch_id": batch_id,
            "destination_id": "destination-test",
            "route_id": "route-test",
            "quantity": 27,
        }

    def test_service_time_sampling_uses_configuration_and_seeded_random(self) -> None:
        domain = self._domain(
            {
                "service_time_distribution": "uniform",
                "sorting_service_time_hours": 0.002,
                "service_time_min_hours": 0.001,
                "service_time_max_hours": 0.003,
            }
        )
        contract = domain.operational.contracts[OperationType.SORTING.value]

        samples = [domain.operational.service_time.sample(contract.service_time) for _ in range(5)]

        self.assertTrue(all(0.001 <= sample <= 0.003 for sample in samples))
        self.assertGreater(len(set(samples)), 1)

    def test_operation_consumes_time_and_releases_resource(self) -> None:
        domain = self._domain({"sorter_capacity_items_per_hour": 2700.0, "conveyor_travel_time_hours": 0.005})
        batch_id = self._assigned_batch(domain)
        domain.runtime.schedule_event(ItemAssigned(0.0, entity_refs=(batch_id,), payload=self._assignment_payload(batch_id)))

        domain.runtime.run_event_limit(3)

        context = next(iter(domain.operational.contexts.values()))
        self.assertEqual(context.state, OperationState.COMPLETED)
        self.assertAlmostEqual(context.service_time, 27 / 2700.0)
        self.assertAlmostEqual(context.travel_time, 0.005)
        self.assertAlmostEqual(domain.runtime.clock.current_time, 0.015)
        self.assertEqual(domain.runtime.reservations.active_reservations(), ())
        self.assertEqual(domain.state.get_batch(batch_id).state, ItemState.SORTED.value)

    def test_resource_contention_creates_waiting_resource_state(self) -> None:
        domain = self._domain(
            {
                "sorter_count": 1,
                "sorter_capacity_items_per_hour": 540.0,
                "conveyor_travel_time_hours": 0.0,
                "operational_retry_delay_hours": 0.01,
            }
        )
        first = self._assigned_batch(domain)
        second = self._assigned_batch(domain)
        domain.runtime.schedule_event(ItemAssigned(0.0, entity_refs=(first,), payload=self._assignment_payload(first)))
        domain.runtime.schedule_event(ItemAssigned(0.0, entity_refs=(second,), payload=self._assignment_payload(second)))

        domain.runtime.run_event_limit(4)

        states = {context.state for context in domain.operational.contexts.values()}
        self.assertIn(OperationState.EXECUTING, states)
        self.assertIn(OperationState.WAITING_RESOURCE, states)
        self.assertEqual(len(domain.runtime.reservations.active_reservations()), 1)

        domain.runtime.run_event_limit(100)

        self.assertEqual(domain.runtime.reservations.active_reservations(), ())
        self.assertIn(domain.state.get_batch(first).state, {ItemState.SORTED.value, ItemState.PACKED.value, ItemState.COMPLETED.value})
        self.assertIn(domain.state.get_batch(second).state, {ItemState.SORTED.value, ItemState.PACKED.value, ItemState.COMPLETED.value})

    def test_queue_capacity_creates_blocking_backpressure(self) -> None:
        domain = self._domain(
            {
                "sorter_count": 1,
                "operation_queue_capacity": 1,
                "sorter_capacity_items_per_hour": 270.0,
                "conveyor_travel_time_hours": 0.0,
                "operational_retry_delay_hours": 0.01,
            }
        )
        batch_ids = [self._assigned_batch(domain) for _ in range(3)]
        for batch_id in batch_ids:
            domain.runtime.schedule_event(ItemAssigned(0.0, entity_refs=(batch_id,), payload=self._assignment_payload(batch_id)))

        domain.runtime.run_event_limit(6)

        self.assertTrue(any(context.state == OperationState.BLOCKED for context in domain.operational.contexts.values()))
        self.assertGreater(domain.runtime.metrics.counters["operation_retries"], 0)

        domain.runtime.run_event_limit(500)

        self.assertEqual(domain.runtime.reservations.active_reservations(), ())
        finished_states = {ItemState.SORTED.value, ItemState.PACKED.value, ItemState.COMPLETED.value}
        self.assertTrue(all(domain.state.get_batch(batch_id).state in finished_states for batch_id in batch_ids))

    def test_starvation_hook_records_idle_without_blocking(self) -> None:
        domain = self._domain()

        domain.operational.record_starvation(OperationType.CLOSING)
        records = domain.operational.drain_timeline_records()

        self.assertEqual(domain.operational.starvation_count, 1)
        self.assertEqual(records[0].phase, "starved")
        self.assertEqual(domain.runtime.metrics.counters["operation_starvation"], 1)

    def test_finite_buffer_capacity_rejects_overflow(self) -> None:
        domain = self._domain({"opening_buffer_capacity": 1})
        first = domain.state.add_entity(domain.entity_factory.create_kty())
        second = domain.state.add_entity(domain.entity_factory.create_kty())

        domain.flow.move_to_buffer(WarehouseBufferName.OPENING, first.entity_id, first)
        with self.assertRaises(InvariantViolation):
            domain.flow.move_to_buffer(WarehouseBufferName.OPENING, second.entity_id, second)

        queue_id = str(domain.buffers.get_buffer(WarehouseBufferName.OPENING).attributes["queue_id"])
        self.assertEqual(domain.runtime.queues.get(queue_id).statistics.overflow_count, 1)

    def test_failure_interrupts_resource_and_repair_returns_idle(self) -> None:
        domain = self._domain({"sorter_count": 1, "sorter_capacity_items_per_hour": 540.0, "repair_time_hours": 0.01})
        batch_id = self._assigned_batch(domain)
        domain.runtime.schedule_event(ItemAssigned(0.0, entity_refs=(batch_id,), payload=self._assignment_payload(batch_id)))
        domain.runtime.run_event_limit(2)
        resource_id = domain.runtime.reservations.active_reservations()[0].resource_id

        domain.operational.failure_runtime.schedule_failure(resource_id, FailureType.SORTER_FAILURE)
        domain.runtime.run_event_limit(10)

        self.assertEqual(domain.runtime.resources.get(resource_id).state, ResourceState.IDLE)
        self.assertEqual(domain.runtime.reservations.active_reservations(), ())
        self.assertTrue(any(context.state == OperationState.FAILED for context in domain.operational.contexts.values()))
        self.assertEqual(domain.runtime.metrics.counters["resource_failures"], 1)
        self.assertEqual(domain.runtime.metrics.counters["resource_repairs"], 1)

    def test_operational_snapshot_restore_preserves_contexts(self) -> None:
        domain = self._domain({"sorter_capacity_items_per_hour": 540.0})
        batch_id = self._assigned_batch(domain)
        domain.runtime.schedule_event(ItemAssigned(0.0, entity_refs=(batch_id,), payload=self._assignment_payload(batch_id)))
        domain.runtime.run_event_limit(2)
        snapshot = domain.operational.create_snapshot()
        original_ids = tuple(domain.operational.contexts)

        domain.operational.contexts.clear()
        domain.operational.starvation_count = 99
        domain.operational.restore_snapshot(snapshot)

        self.assertEqual(tuple(domain.operational.contexts), original_ids)
        self.assertEqual(domain.operational.starvation_count, snapshot.starvation_count)

    def test_operational_timeline_contains_travel_and_release_phases(self) -> None:
        domain = self._domain({"sorter_capacity_items_per_hour": 2700.0, "conveyor_travel_time_hours": 0.005})
        batch_id = self._assigned_batch(domain)
        domain.runtime.schedule_event(ItemAssigned(0.0, entity_refs=(batch_id,), payload=self._assignment_payload(batch_id)))
        domain.runtime.run_event_limit(3)

        phases = [record.phase for record in domain.operational.drain_timeline_records()]

        self.assertIn("travel_started", phases)
        self.assertIn("travel_finished", phases)
        self.assertIn("resource_released", phases)


if __name__ == "__main__":
    unittest.main()
