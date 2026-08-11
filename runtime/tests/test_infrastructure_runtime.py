import unittest

from runtime import BaseEvent, SimulationRuntime
from runtime.contracts import InvariantViolation
from runtime.dispatcher import EventExecutionResult
from runtime.random import SimulationRandom
from runtime.resources import Resource
from runtime.queues import SimulationQueue


class InfrastructureRuntimeTests(unittest.TestCase):
    def test_random_streams_are_reproducible_and_independent(self) -> None:
        left = SimulationRandom(42)
        right = SimulationRandom(42)

        self.assertEqual([left.random("entity") for _ in range(3)], [right.random("entity") for _ in range(3)])
        self.assertNotEqual(left.random("entity"), left.random("resource"))

    def test_metrics_logging_and_runtime_execution(self) -> None:
        runtime = SimulationRuntime(seed=7)

        def handler(event: BaseEvent, runtime_obj: SimulationRuntime) -> EventExecutionResult:
            return EventExecutionResult((BaseEvent("", "done", event.scheduled_time + 1.0),))

        runtime.register_event_handler("start", handler)
        runtime.register_event_handler("done", lambda event, runtime_obj: None)
        runtime.schedule_event(BaseEvent("", "start", 1.0))

        executed = runtime.run_event_limit(2)

        self.assertEqual([event.event_type for event in executed], ["start", "done"])
        self.assertEqual(runtime.metrics.counters["events_executed"], 2)
        self.assertEqual([entry.action for entry in runtime.logger.entries], ["event_started", "event_finished", "event_started", "event_finished"])

    def test_snapshot_and_replay_are_deterministic(self) -> None:
        runtime = SimulationRuntime(seed=9)

        def tick(event: BaseEvent, runtime_obj: SimulationRuntime) -> EventExecutionResult:
            next_index = event.payload.get("index", 0) + 1
            if next_index >= 3:
                return EventExecutionResult()
            return EventExecutionResult((BaseEvent("", "tick", event.scheduled_time + 1.0, payload={"index": next_index}),))

        runtime.register_event_handler("tick", tick)
        runtime.schedule_event(BaseEvent("", "tick", 0.0, payload={"index": 0}))
        snapshot = runtime.create_snapshot()

        left = runtime.replay(snapshot, event_limit=3)
        right = runtime.replay(snapshot, event_limit=3)

        self.assertTrue(runtime.replay_runtime.compare(left, right))

    def test_snapshot_restore_preserves_queue_statistics(self) -> None:
        runtime = SimulationRuntime(seed=10)
        queue: SimulationQueue[str] = SimulationQueue("audit-queue", capacity=3)
        runtime.queues.register(queue)
        queue.enqueue("first", "first", current_time=0.0)
        queue.enqueue("second", "second", current_time=1.0)
        queue.dequeue(current_time=2.0)
        snapshot = runtime.create_snapshot()

        queue.dequeue(current_time=3.0)
        runtime.restore_snapshot(snapshot)

        restored = runtime.queues.get("audit-queue")
        self.assertEqual(restored.size, 1)
        self.assertEqual(restored.statistics.enqueued_count, 2)
        self.assertEqual(restored.statistics.dequeued_count, 1)
        self.assertEqual(restored.statistics.max_size, 2)
        self.assertEqual(restored.statistics.total_wait_time, 2.0)

    def test_validation_stops_missing_resource_reference(self) -> None:
        runtime = SimulationRuntime()
        runtime.register_event_handler("needs_resource", lambda event, runtime_obj: None)
        runtime.schedule_event(BaseEvent("", "needs_resource", 0.0, resource_refs=("missing",)))

        with self.assertRaises(InvariantViolation):
            runtime.run_event_limit(1)

    def test_resource_reference_executes_when_registered(self) -> None:
        runtime = SimulationRuntime()
        runtime.resources.register(Resource("r1", "generic"))
        runtime.register_event_handler("uses_resource", lambda event, runtime_obj: None)
        runtime.schedule_event(BaseEvent("", "uses_resource", 0.0, resource_refs=("r1",)))

        executed = runtime.run_event_limit(1)

        self.assertEqual(executed[0].event_type, "uses_resource")
        self.assertEqual(runtime.resources.get("r1").occupied_capacity, 0)


if __name__ == "__main__":
    unittest.main()
