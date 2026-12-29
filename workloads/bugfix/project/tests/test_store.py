import unittest
from tinyq import Store


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.store = Store(clock=lambda: self.now)

    def test_priority_beats_age(self):
        self.store.add("old", priority=1, run_at=10)
        self.store.add("urgent", priority=9, run_at=500)
        self.assertEqual(self.store.claim()["name"], "urgent")

    def test_oldest_first_within_priority(self):
        self.store.add("b", run_at=20)
        self.store.add("a", run_at=10)
        self.assertEqual([self.store.claim()["name"] for _ in range(2)], ["a", "b"])

    def test_future_jobs_wait(self):
        self.store.add("later", run_at=2000)
        self.assertIsNone(self.store.claim())

    def test_running_job_is_not_handed_out_twice(self):
        self.store.add("only")
        self.assertIsNotNone(self.store.claim(lease=30))
        self.now += 10
        self.assertIsNone(self.store.claim())

    def test_expired_lease_is_released(self):
        self.store.add("only")
        self.store.claim(lease=30)
        self.now += 31
        self.assertEqual(self.store.claim()["attempts"], 2)
