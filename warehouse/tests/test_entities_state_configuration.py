import unittest

from runtime import SimulationRuntime
from runtime.contracts import InvariantViolation
from warehouse import ItemBatch, KTY, WarehouseConfiguration, WarehouseDomain
from warehouse.lifecycle import ItemState, KTYState
from warehouse.validation import WarehouseValidation


class WarehouseEntitiesStateConfigurationTests(unittest.TestCase):
    def test_baseline_configuration_contains_p2_parameters(self) -> None:
        config = WarehouseConfiguration.baseline()

        self.assertEqual(config.items_per_hour, 100000.0)
        self.assertEqual(config.items_per_kty, 27)
        self.assertEqual(config.kty_per_pallet, 20)
        self.assertEqual(config.destination_count, 400)
        self.assertEqual(config.outbound_gate_count, 24)
        self.assertEqual(config.kty_pallets_per_truck, 16)
        self.assertEqual(config.kty_per_truck, 320)
        self.assertEqual(config.items_per_truck, 8640)
        self.assertEqual(config.outbound_capacity_items_per_hour, 103680.0)

    def test_configuration_overrides_are_explicit(self) -> None:
        config = WarehouseConfiguration.from_overrides({"items_per_hour": 80000.0})

        self.assertEqual(config.items_per_hour, 80000.0)
        self.assertEqual(config.scenario_overrides["items_per_hour"], 80000.0)
        with self.assertRaises(ValueError):
            WarehouseConfiguration.from_overrides({"hidden_constant": 1})

    def test_entity_factory_creates_runtime_entities_and_batches(self) -> None:
        domain = WarehouseDomain(SimulationRuntime())

        kty = domain.entity_factory.create_kty()
        batch = domain.entity_factory.create_item_batch(100)
        domain.state.add_entity(kty)
        domain.state.add_batch(batch)

        self.assertIsInstance(kty, KTY)
        self.assertIsInstance(batch, ItemBatch)
        self.assertTrue(domain.runtime.entities.exists(kty.entity_id))
        self.assertTrue(domain.runtime.entities.exists(batch.batch_id))
        self.assertEqual(batch.quantity, 100)

    def test_warehouse_state_updates_domain_lifecycle(self) -> None:
        domain = WarehouseDomain(SimulationRuntime())
        kty = domain.state.add_entity(domain.entity_factory.create_kty())
        batch = domain.state.add_batch(domain.entity_factory.create_item_batch(27))

        updated_kty = domain.state.update_entity_state(kty.entity_id, KTYState.OPENED.value)
        updated_batch = domain.state.update_batch_state(batch.batch_id, ItemState.SCANNED.value)

        self.assertEqual(updated_kty.state, KTYState.OPENED.value)
        self.assertEqual(updated_batch.state, ItemState.SCANNED.value)

    def test_domain_validation_checks_warehouse_invariants(self) -> None:
        domain = WarehouseDomain(SimulationRuntime())
        validation = WarehouseValidation(domain.configuration, domain.state)

        validation.validate_kty_weight(30.0)
        validation.validate_item_size(320.0)
        with self.assertRaises(InvariantViolation):
            validation.validate_kty_weight(31.0)
        with self.assertRaises(InvariantViolation):
            validation.validate_item_size(321.0)


if __name__ == "__main__":
    unittest.main()
