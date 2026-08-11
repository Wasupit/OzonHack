import unittest

from runtime.clock import SimulationClock
from runtime.contracts import InvariantViolation
from runtime.dispatcher import EventDispatcher, EventExecutionResult
from runtime.entities import EntityLifecycleState, EntityRegistry
from runtime.events import BaseEvent, EventRegistry, RuntimeEventBus
from runtime.queues import QueuePolicy, SimulationQueue
from runtime.resources import ReservationRuntime, Resource, ResourceRegistry, ResourceState
from runtime.scheduler import SimulationScheduler


class EntityResourceQueueDispatcherTests(unittest.TestCase):
    def test_entity_and_batch_lifecycle(self) -> None:
        registry = EntityRegistry()
        entity = registry.create_entity("generic_item", creation_time=1.0)
        batch = registry.create_batch("generic_batch", 100, creation_time=1.0)

        registry.transition_entity(entity.entity_id, EntityLifecycleState.ACTIVE)
        registry.transition_batch(batch.batch_id, EntityLifecycleState.ACTIVE)

        self.assertEqual(registry.entity_count(), 1)
        self.assertEqual(registry.batch_count(), 1)
        self.assertTrue(registry.exists(batch.batch_id))
        with self.assertRaises(InvariantViolation):
            registry.transition_entity(entity.entity_id, EntityLifecycleState.CREATED)

    def test_resource_reservation_lifecycle(self) -> None:
        resources = ResourceRegistry()
        resources.register(Resource("resource-1", "generic", capacity=2))
        reservations = ReservationRuntime(resources)

        reservation = reservations.request("resource-1", owner_event_id="event-1")
        reservations.start(reservation.reservation_id)
        self.assertEqual(resources.get("resource-1").state, ResourceState.BUSY)

        reservations.release(reservation.reservation_id)
        self.assertEqual(resources.get("resource-1").state, ResourceState.IDLE)
        with self.assertRaises(InvariantViolation):
            reservations.release(reservation.reservation_id)

    def test_capacity_queue_rejects_overflow(self) -> None:
        queue: SimulationQueue[str] = SimulationQueue("q1", capacity=1)
        queue.enqueue("a", "A")
        with self.assertRaises(InvariantViolation):
            queue.enqueue("b", "B")
        self.assertEqual(queue.statistics.overflow_count, 1)

    def test_priority_queue_orders_by_priority_then_sequence(self) -> None:
        queue: SimulationQueue[str] = SimulationQueue("priority", policy=QueuePolicy.PRIORITY)
        queue.enqueue("low", "low", priority=10)
        queue.enqueue("high1", "high1", priority=1)
        queue.enqueue("high2", "high2", priority=1)

        self.assertEqual(queue.dequeue().item_id, "high1")
        self.assertEqual(queue.dequeue().item_id, "high2")
        self.assertEqual(queue.dequeue().item_id, "low")

    def test_dispatcher_executes_handler_and_child_event(self) -> None:
        clock = SimulationClock()
        scheduler = SimulationScheduler()
        registry = EventRegistry()
        bus = RuntimeEventBus()
        seen_signals: list[str] = []
        bus.subscribe("*", lambda signal: seen_signals.append(signal.signal_type))

        def handler(event: BaseEvent, runtime: object) -> EventExecutionResult:
            return EventExecutionResult((BaseEvent("", "child", event.scheduled_time + 1.0),))

        def child_handler(event: BaseEvent, runtime: object) -> None:
            return None

        registry.register("parent", handler)
        registry.register("child", child_handler)
        scheduler.schedule(BaseEvent("", "parent", 2.0))
        clock.run_event_limit(1)

        dispatcher = EventDispatcher(clock=clock, scheduler=scheduler, event_registry=registry, event_bus=bus)
        executed = dispatcher.execute_next(runtime={})

        self.assertEqual(executed.event_type if executed else None, "parent")
        self.assertEqual(clock.current_time, 2.0)
        self.assertEqual(scheduler.pending_count(), 1)
        self.assertEqual(scheduler.peek_next().event_type, "child")
        self.assertEqual(seen_signals, ["event_started", "event_finished"])


if __name__ == "__main__":
    unittest.main()
