import unittest
from tinyq import Store, Worker


class WorkerTest(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.store = Store(clock=lambda: self.now)

    def test_success(self):
        seen = []
        job = self.store.add("hello", {"who": "ada"})
        self.assertEqual(Worker(self.store, {"hello": lambda who: seen.append(who)}).run_once(), "done")
        self.assertEqual((seen, self.store.get(job)["state"]), (["ada"], "done"))

    def test_dead_after_max_attempts(self):
        def boom():
            raise RuntimeError("no")
        self.store.add("boom")
        worker, results = Worker(self.store, {"boom": boom}, max_attempts=3), []
        for _ in range(6):
            results.append(worker.run_once())
            self.now += 1000
        self.assertEqual(results, ["retry", "retry", "dead", None, None, None])

    def test_retry_waits_for_backoff(self):
        def boom():
            raise RuntimeError("no")
        job = self.store.add("boom")
        Worker(self.store, {"boom": boom}).run_once()
        self.assertEqual(self.store.get(job)["run_at"], 1002.0)

    def test_unknown_job_is_dead(self):
        self.store.add("mystery")
        self.assertEqual(Worker(self.store, {}).run_once(), "dead")
