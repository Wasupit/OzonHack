import unittest

from runtime import SimulationRuntime
from runtime.contracts import InvariantViolation
from warehouse import ExceptionDecision, WarehouseBufferName, WarehouseConfiguration, WarehouseDomain
from warehouse.lifecycle import ItemState, KTYState


class WarehouseRoutingBuffersFlowTests(unittest.TestCase):
    def test_default_buffers_use_runtime_queues(self) -> None:
        domain = WarehouseDomain(SimulationRuntime())
        domain.buffers.create_default_buffers()
        kty = domain.state.add_entity(domain.entity_factory.create_kty())

        domain.flow.move_to_buffer(WarehouseBufferName.OPENING, kty.entity_id, kty)

        self.assertEqual(domain.buffers.occupancy(WarehouseBufferName.OPENING), 1)
        self.assertIs(domain.flow.remove_from_buffer(WarehouseBufferName.OPENING), kty)

    def test_capacity_buffer_rejects_overflow(self) -> None:
        domain = WarehouseDomain(SimulationRuntime(), WarehouseConfiguration.from_overrides({"inbound_buffer_capacity": 1}))
        domain.buffers.create_default_buffers()
        first = domain.state.add_entity(domain.entity_factory.create_kty())
        second = domain.state.add_entity(domain.entity_factory.create_kty())

        domain.flow.move_to_buffer(WarehouseBufferName.INBOUND, first.entity_id, first)
        with self.assertRaises(InvariantViolation):
            domain.flow.move_to_buffer(WarehouseBufferName.INBOUND, second.entity_id, second)

    def test_routing_initializes_400_destinations_and_assigns_route(self) -> None:
        domain = WarehouseDomain(SimulationRuntime())
        batch = domain.state.add_batch(domain.entity_factory.create_item_batch(27))

        destination = domain.routing.assign_destination(batch.batch_id)
        route = domain.routing.assign_route(destination.entity_id)

        self.assertEqual(len(domain.state.destinations), 400)
        self.assertEqual(route.attributes["destination_id"], destination.entity_id)
        self.assertEqual(domain.state.get_batch(batch.batch_id).attributes["destination_id"], destination.entity_id)

    def test_item_routing_is_mixed_conserved_and_deterministic(self) -> None:
        first = WarehouseDomain(SimulationRuntime(seed=9))
        second = WarehouseDomain(SimulationRuntime(seed=9))
        first_batch = first.state.add_batch(first.entity_factory.create_item_batch(27))
        second_batch = second.state.add_batch(second.entity_factory.create_item_batch(27))

        first_allocations = first.routing.assign_item_destinations(first_batch.batch_id, first_batch.quantity)
        second_allocations = second.routing.assign_item_destinations(second_batch.batch_id, second_batch.quantity)
        first_signature = tuple((destination.entity_id, route.entity_id, quantity) for destination, route, quantity in first_allocations)
        second_signature = tuple((destination.entity_id, route.entity_id, quantity) for destination, route, quantity in second_allocations)

        self.assertEqual(first_signature, second_signature)
        self.assertEqual(sum(quantity for _destination_id, _route_id, quantity in first_signature), 27)
        self.assertGreater(len(first_signature), 1)

    def test_multi_item_routing_reaches_all_400_destinations(self) -> None:
        domain = WarehouseDomain(SimulationRuntime(seed=9))
        destination_volumes: dict[int, int] = {}

        for _ in range(320):
            batch = domain.state.add_batch(domain.entity_factory.create_item_batch(27))
            allocations = domain.routing.assign_item_destinations(batch.batch_id, batch.quantity)
            self.assertEqual(tuple(quantity for _destination, _route, quantity in allocations), (22, 5))
            for destination, _route, quantity in allocations:
                index = int(destination.attributes["index"])
                destination_volumes[index] = destination_volumes.get(index, 0) + quantity

        self.assertEqual(set(destination_volumes), set(range(400)))
        self.assertEqual(sum(destination_volumes[index] for index in range(80)), 320 * 22)
        self.assertEqual(sum(destination_volumes[index] for index in range(80, 400)), 320 * 5)

    def test_lifecycle_flow_transitions(self) -> None:
        domain = WarehouseDomain(SimulationRuntime())
        kty = domain.state.add_entity(domain.entity_factory.create_kty())
        batch = domain.state.add_batch(domain.entity_factory.create_item_batch(27))

        domain.flow.transition_kty(kty.entity_id, KTYState.OPENED)
        domain.flow.transition_kty(kty.entity_id, KTYState.EMPTY)
        domain.flow.transition_item_batch(batch.batch_id, ItemState.SCANNED)

        self.assertEqual(domain.state.ktys[kty.entity_id].state, KTYState.EMPTY.value)
        self.assertEqual(domain.state.item_batches[batch.batch_id].state, ItemState.SCANNED.value)

    def test_exception_runtime_uses_configuration(self) -> None:
        config = WarehouseConfiguration.from_overrides({"barcode_failure_probability": 1.0})
        domain = WarehouseDomain(SimulationRuntime(seed=1), config)

        decision = domain.exceptions.classify_batch("batch-1")

        self.assertEqual(decision, ExceptionDecision.BARCODE_FAILURE)
        self.assertEqual(domain.exceptions.exceptions, [("batch-1", ExceptionDecision.BARCODE_FAILURE)])


if __name__ == "__main__":
    unittest.main()
