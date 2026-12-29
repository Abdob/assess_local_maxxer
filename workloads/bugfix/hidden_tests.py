"""Run on the agent's code after it finishes. Same behaviour as the visible tests, different values."""
import unittest
from datetime import datetime
from tinyq import Cron, Store, Worker, delay


def nxt(expression, *when):
    return Cron(expression).next_after(datetime(*when))


class Hidden(unittest.TestCase):
    def setUp(self):
        self.now = 5000.0
        self.store = Store(clock=lambda: self.now)

    def test_backoff(self):
        self.assertEqual([delay(1, base=5), delay(4, base=5), delay(3, base=100, cap=150)], [5, 40, 150])

    def test_cron_last_minute(self):
        self.assertEqual(nxt("59 23 * * *", 2026, 6, 1, 23, 58), datetime(2026, 6, 1, 23, 59))
        self.assertEqual(nxt("* * * * *", 2026, 6, 1, 23, 58), datetime(2026, 6, 1, 23, 59))

    def test_cron_range_steps(self):
        self.assertEqual(nxt("0-45/15 * * * *", 2026, 6, 1, 4, 31), datetime(2026, 6, 1, 4, 45))

    def test_cron_minute_before_now_in_later_hour(self):
        self.assertEqual(nxt("*/20 8-10 * * *", 2026, 6, 1, 5, 30), datetime(2026, 6, 1, 8, 0))

    def test_cron_saturday(self):
        self.assertEqual(nxt("15 10 * * 6", 2026, 6, 1, 0, 0), datetime(2026, 6, 6, 10, 15))

    def test_cron_either_day_field(self):
        self.assertEqual(nxt("0 12 20 * 1", 2026, 6, 16, 0, 0), datetime(2026, 6, 20, 12, 0))
        self.assertEqual(nxt("0 12 20 * 1", 2026, 6, 21, 0, 0), datetime(2026, 6, 22, 12, 0))

    def test_cron_only_day_of_month(self):
        self.assertEqual(nxt("0 12 20 * *", 2026, 6, 21, 0, 0), datetime(2026, 7, 20, 12, 0))

    def test_store_order(self):
        for name, priority, run_at in (("c", 1, 5), ("a", 5, 90), ("b", 5, 95), ("d", 0, 1)):
            self.store.add(name, priority=priority, run_at=run_at)
        self.assertEqual([self.store.claim()["name"] for _ in range(4)], ["a", "b", "c", "d"])

    def test_store_lease(self):
        self.store.add("x"), self.store.add("y")
        self.store.claim(lease=10), self.store.claim(lease=100)
        self.now += 50
        self.assertEqual(self.store.release_expired(), 1)
        self.assertEqual(self.store.counts(), {"ready": 1, "running": 1})

    def test_worker_single_attempt(self):
        def boom():
            raise ValueError("x")
        self.store.add("boom")
        self.assertEqual(Worker(self.store, {"boom": boom}, max_attempts=1).run_once(), "dead")

    def test_worker_second_retry_waits_longer(self):
        def boom():
            raise ValueError("x")
        job, worker = self.store.add("boom"), Worker(self.store, {"boom": boom}, max_attempts=5)
        worker.run_once()
        self.now = 6000.0
        worker.run_once()
        self.assertEqual(self.store.get(job)["run_at"], 6004.0)


if __name__ == "__main__":
    unittest.main()
