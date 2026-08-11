import unittest

from runtime import SimulationRuntime
from warehouse import InboundBatchArrived, InboundPalletArrived, KTYOpened, PalletCreated, SortingCompleted, WarehouseConfiguration, WarehouseDomain
from warehouse.buffers import WarehouseBufferName
from warehouse.events import BarcodeFailed, BarcodeRead
from warehouse.lifecycle import ItemState, KTYState


class WarehouseProcessesEventsTests(unittest.TestCase):
    def _domain(self, overrides: dict[str, object] | None = None) -> WarehouseDomain:
        config = WarehouseConfiguration.from_overrides(overrides or {"kty_reuse_ratio": 1.0, "kty_damage_ratio": 0.0})
        domain = WarehouseDomain(SimulationRuntime(seed=11), config)
        domain.initialize_static_domain()
        domain.register_mandatory_processes()
        return domain

    def test_mandatory_processes_register_domain_events(self) -> None:
        domain = self._domain()

        registered = set(domain.runtime.event_registry.registered_event_types())

        self.assertIn("InboundBatchArrived", registered)
        self.assertIn("KTYOpened", registered)
        self.assertIn("BarcodeRead", registered)
        self.assertIn("ItemAssigned", registered)
        self.assertIn("KTYCompleted", registered)
        self.assertIn("TruckDeparted", registered)
        self.assertEqual(len(domain.process_registry.processes), 14)

    def test_pallet_opening_creates_twenty_kty_and_child_events(self) -> None:
        domain = self._domain()
        pallet = domain.state.add_entity(domain.entity_factory.create_pallet())
        domain.runtime.schedule_event(InboundPalletArrived(0.0, entity_refs=(pallet.entity_id,), payload={"pallet_id": pallet.entity_id}))

        domain.runtime.run_event_limit(3)
        pending_types = [event.event_type for event in domain.runtime.scheduler.pending_events()]

        self.assertEqual(len(domain.state.ktys), domain.configuration.kty_per_pallet)
        self.assertEqual(domain.buffers.occupancy(WarehouseBufferName.OPENING), domain.configuration.kty_per_pallet)
        self.assertEqual(pending_types.count("KTYOpened"), domain.configuration.kty_per_pallet)
        self.assertIn("PalletOpened", pending_types)

    def test_items_per_hour_controls_inbound_pallet_spacing(self) -> None:
        fast = self._domain({"operational_enabled": False, "items_per_hour": 120000.0})
        slow = self._domain({"operational_enabled": False, "items_per_hour": 80000.0})
        for domain in (fast, slow):
            domain.runtime.schedule_event(InboundBatchArrived(0.0, payload={"pallet_count": 2}))
            domain.runtime.run_event_limit(1)

        fast_times = [
            event.scheduled_time
            for event in fast.runtime.scheduler.pending_events()
            if event.event_type == "InboundPalletArrived"
        ]
        slow_times = [
            event.scheduled_time
            for event in slow.runtime.scheduler.pending_events()
            if event.event_type == "InboundPalletArrived"
        ]

        self.assertEqual(fast_times[0], slow_times[0])
        self.assertLess(fast_times[1], slow_times[1])

    def test_kty_opening_preserves_batch_size_and_reuse_flow(self) -> None:
        domain = self._domain()
        kty = domain.state.add_entity(domain.entity_factory.create_kty())
        domain.runtime.schedule_event(KTYOpened(0.0, entity_refs=(kty.entity_id,), payload={"kty_id": kty.entity_id}))

        domain.runtime.run_event_limit(3)

        self.assertEqual(len(domain.state.item_batches), 1)
        batch = next(iter(domain.state.item_batches.values()))
        self.assertEqual(batch.quantity, domain.configuration.items_per_kty)
        self.assertEqual(domain.runtime.metrics.counters["warehouse_kty_reuse"], 1)
        self.assertIn("ReusableKTYAccepted", [event.event_type for event in domain.runtime.scheduler.pending_events()])

    def test_identification_assigns_item_destinations_and_routes(self) -> None:
        domain = self._domain()
        batch = domain.state.add_batch(domain.entity_factory.create_item_batch(27))
        domain.state.update_batch_state(batch.batch_id, ItemState.SCANNED.value)
        domain.runtime.schedule_event(BarcodeRead(0.0, entity_refs=(batch.batch_id,), payload={"batch_id": batch.batch_id}))

        domain.runtime.run_event_limit(3)
        updated = domain.state.get_batch(batch.batch_id)

        self.assertEqual(updated.state, ItemState.ASSIGNED.value)
        allocations = updated.attributes["destination_allocations"]
        self.assertEqual(sum(quantity for _destination_id, _route_id, quantity in allocations), batch.quantity)
        self.assertGreater(len(allocations), 1)
        self.assertEqual(
            [event.event_type for event in domain.runtime.scheduler.pending_events()].count("ItemAssigned"),
            len(allocations),
        )

    def test_packing_uses_empty_kty_buffer_and_preserves_batch_quantity(self) -> None:
        domain = self._domain()
        batch = domain.state.add_batch(domain.entity_factory.create_item_batch(27))
        domain.state.update_batch_state(batch.batch_id, ItemState.SORTED.value)
        empty_kty = domain.state.add_entity(domain.entity_factory.create_new_kty())
        domain.flow.move_to_buffer(WarehouseBufferName.EMPTY_KTY, empty_kty.entity_id, empty_kty)
        domain.state.update_batch_attributes(
            batch.batch_id,
            sorted_quantity=27,
            packed_quantity=0,
            sealed_quantity=0,
        )
        domain.runtime.schedule_event(
            SortingCompleted(
                0.0,
                entity_refs=(batch.batch_id,),
                payload={
                    "batch_id": batch.batch_id,
                    "destination_id": "destination-test",
                    "route_id": "route-test",
                    "quantity": 27,
                    "fragment_id": "fragment-test",
                },
            )
        )

        domain.runtime.run_event_limit(3)

        self.assertEqual(domain.state.get_batch(batch.batch_id).state, ItemState.PACKED.value)
        self.assertEqual(domain.state.ktys[empty_kty.entity_id].state, KTYState.FILLING.value)
        self.assertEqual(domain.runtime.scheduler.peek_next().event_type, "KTYFilled")
        self.assertEqual(domain.state.ktys[empty_kty.entity_id].attributes["destination_id"], "destination-test")

    def test_packing_accumulates_multiple_batches_for_one_destination(self) -> None:
        domain = self._domain({"operational_enabled": False, "kty_reuse_ratio": 1.0, "kty_damage_ratio": 0.0})
        first = domain.state.add_batch(domain.entity_factory.create_item_batch(10))
        second = domain.state.add_batch(domain.entity_factory.create_item_batch(17))
        for batch in (first, second):
            domain.state.update_batch_state(batch.batch_id, ItemState.SORTED.value)
            domain.state.update_batch_attributes(
                batch.batch_id,
                sorted_quantity=batch.quantity,
                packed_quantity=0,
                sealed_quantity=0,
            )
        empty_kty = domain.state.add_entity(domain.entity_factory.create_new_kty())
        domain.flow.move_to_buffer(WarehouseBufferName.EMPTY_KTY, empty_kty.entity_id, empty_kty)
        for batch in (first, second):
            domain.runtime.schedule_event(
                SortingCompleted(
                    0.0,
                    entity_refs=(batch.batch_id,),
                    payload={
                        "batch_id": batch.batch_id,
                        "destination_id": "destination-test",
                        "route_id": "route-test",
                        "quantity": batch.quantity,
                    },
                )
            )

        domain.runtime.run_event_limit(2)
        updated = domain.state.ktys[empty_kty.entity_id]

        self.assertEqual(updated.attributes["fill_count"], 27)
        self.assertEqual(updated.attributes["closure_reason"], "full")
        self.assertEqual(
            updated.attributes["contributions"],
            ((first.batch_id, 10), (second.batch_id, 17)),
        )

    def test_outbound_assigns_truck_and_gate(self) -> None:
        domain = self._domain()
        pallet = domain.state.add_entity(domain.entity_factory.create_outbound_pallet(kty_ids=("kty-1",), route_id="route-test"))
        domain.runtime.schedule_event(PalletCreated(0.0, entity_refs=(pallet.entity_id,), payload={"pallet_id": pallet.entity_id, "route_id": "route-test"}))

        domain.runtime.run_event_limit(3)
        domain.process_registry.finalize_pending()
        updated = domain.state.outbound_pallets[pallet.entity_id]

        self.assertIn("truck_id", updated.attributes)
        self.assertIn("gate_id", updated.attributes)
        self.assertEqual(domain.buffers.occupancy(WarehouseBufferName.OUTBOUND), 1)
        self.assertEqual(domain.runtime.scheduler.peek_next().event_type, "TruckAssigned")

    def test_exception_process_records_explicit_barcode_failure(self) -> None:
        domain = self._domain()
        batch = domain.state.add_batch(domain.entity_factory.create_item_batch(1))
        domain.state.update_batch_state(batch.batch_id, ItemState.SCANNED.value)
        domain.state.update_batch_attributes(batch.batch_id, exception_decision="barcode_failure")
        domain.flow.transition_item_batch(batch.batch_id, ItemState.EXCEPTION)
        domain.runtime.schedule_event(BarcodeFailed(0.0, entity_refs=(batch.batch_id,), payload={"batch_id": batch.batch_id}))

        domain.runtime.run_event_limit(3)

        self.assertEqual(domain.exceptions.exceptions[-1][1].value, "barcode_failure")
        self.assertEqual(domain.state.get_batch(batch.batch_id).state, ItemState.COMPLETED.value)


if __name__ == "__main__":
    unittest.main()
