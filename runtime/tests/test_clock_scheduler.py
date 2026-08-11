import unittest

from runtime.clock import SimulationClock
from runtime.contracts import InvariantViolation
from runtime.events import BaseEvent
from runtime.scheduler import SimulationScheduler


class ClockSchedulerTests(unittest.TestCase):
    def test_scheduler_orders_by_time_priority_and_sequence(self) -> None:
        scheduler = SimulationScheduler()
        e1 = scheduler.schedule(BaseEvent("", "late", 10.0, priority=1))
        e2 = scheduler.schedule(BaseEvent("", "same_time_low_priority", 5.0, priority=20))
        e3 = scheduler.schedule(BaseEvent("", "same_time_high_priority", 5.0, priority=5))
        e4 = scheduler.schedule(BaseEvent("", "same_time_high_priority_second", 5.0, priority=5))

        self.assertEqual((e1.sequence_id, e2.sequence_id, e3.sequence_id, e4.sequence_id), (0, 1, 2, 3))
        self.assertEqual(
            [scheduler.advance().event_type for _ in range(4)],
            ["same_time_high_priority", "same_time_high_priority_second", "same_time_low_priority", "late"],
        )

    def test_scheduler_rejects_past_events(self) -> None:
        scheduler = SimulationScheduler()
        with self.assertRaises(InvariantViolation):
            scheduler.schedule(BaseEvent("", "past", 1.0), current_time=2.0)

    def test_clock_advances_only_monotonically(self) -> None:
        clock = SimulationClock()
        clock.run()
        self.assertTrue(clock.is_running)
        clock.advance_to(5.0)
        clock.record_event_executed()
        self.assertEqual(clock.current_time, 5.0)
        self.assertEqual(clock.event_counter, 1)
        with self.assertRaises(InvariantViolation):
            clock.advance_to(4.0)

    def test_clock_event_limit(self) -> None:
        clock = SimulationClock()
        clock.run_event_limit(1)
        self.assertTrue(clock.can_execute_next(0.0))
        clock.record_event_executed()
        self.assertFalse(clock.can_execute_next(1.0))


if __name__ == "__main__":
    unittest.main()
