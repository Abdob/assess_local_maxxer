"""Job storage in SQLite."""
import json
import sqlite3
import time

SCHEMA = """CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    payload TEXT NOT NULL,
    priority INTEGER NOT NULL,
    run_at REAL NOT NULL,
    state TEXT NOT NULL DEFAULT 'ready',
    attempts INTEGER NOT NULL DEFAULT 0,
    lease_until REAL,
    error TEXT)"""


class Store:
    def __init__(self, path=":memory:", clock=time.time):
        self.clock = clock
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute(SCHEMA)

    def add(self, name, payload=None, priority=0, run_at=None):
        when = self.clock() if run_at is None else run_at
        return self.db.execute("INSERT INTO jobs (name, payload, priority, run_at) VALUES (?, ?, ?, ?)",
                               (name, json.dumps(payload or {}), priority, when)).lastrowid

    def get(self, job_id):
        row = self.db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return dict(row, payload=json.loads(row["payload"])) if row else None

    def claim(self, lease=30.0):
        """Take the most urgent due job, or return None."""
        now = self.clock()
        self.release_expired()
        self.db.execute("BEGIN IMMEDIATE")
        row = self.db.execute("SELECT id FROM jobs WHERE state = 'ready' AND run_at <= ? "
                              "ORDER BY run_at, priority DESC, id LIMIT 1", (now,)).fetchone()
        if row:
            self.db.execute("UPDATE jobs SET state = 'running', attempts = attempts + 1, lease_until = ? WHERE id = ?",
                            (now + lease, row["id"]))
        self.db.execute("COMMIT")
        return self.get(row["id"]) if row else None

    def release_expired(self):
        """Make jobs ready again whose worker disappeared. Returns how many."""
        return self.db.execute("UPDATE jobs SET state = 'ready', lease_until = NULL "
                               "WHERE state = 'running' AND lease_until > ?", (self.clock(),)).rowcount

    def finish(self, job_id):
        self.db.execute("UPDATE jobs SET state = 'done', lease_until = NULL WHERE id = ?", (job_id,))

    def retry(self, job_id, delay, error):
        self.db.execute("UPDATE jobs SET state = 'ready', lease_until = NULL, run_at = ?, error = ? WHERE id = ?",
                        (self.clock() + delay, error, job_id))

    def bury(self, job_id, error):
        self.db.execute("UPDATE jobs SET state = 'dead', lease_until = NULL, error = ? WHERE id = ?", (error, job_id))

    def counts(self):
        return dict(self.db.execute("SELECT state, COUNT(*) FROM jobs GROUP BY state").fetchall())
