"""Runs jobs from a Store."""
from . import backoff


class Worker:
    def __init__(self, store, handlers, max_attempts=3, delay=backoff.delay):
        self.store, self.handlers = store, handlers
        self.max_attempts, self.delay = max_attempts, delay

    def run_once(self):
        """Run one due job. Returns "done", "retry" or "dead", or None if nothing is due."""
        job = self.store.claim()
        if job is None:
            return None
        handler = self.handlers.get(job["name"])
        if handler is None:
            self.store.bury(job["id"], f"no handler for {job['name']}")
            return "dead"
        try:
            handler(**job["payload"])
        except Exception as e:
            error = f"{type(e).__name__}: {e}"
            if job["attempts"] > self.max_attempts:
                self.store.bury(job["id"], error)
                return "dead"
            self.store.retry(job["id"], self.delay(job["attempts"]), error)
            return "retry"
        self.store.finish(job["id"])
        return "done"
