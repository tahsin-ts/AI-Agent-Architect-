"""Q5b. Durable state: job leases, step checkpoints, idempotency
keys and a dead-letter table, all in one SQLite file."""
import json, sqlite3, threading, time

DDL = """
CREATE TABLE IF NOT EXISTS jobs (
  job_id TEXT PRIMARY KEY, request TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'queued',
  owner TEXT, lease_until REAL, tries INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS checkpoints (
  job_id TEXT PRIMARY KEY, step INTEGER NOT NULL,
  state TEXT NOT NULL, saved_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS idem (
  key TEXT PRIMARY KEY, result TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dead_letters (
  job_id TEXT PRIMARY KEY, error TEXT, state TEXT);
"""

class Durable:
    def __init__(self, path=":memory:", clock=time.time):
        self.db = sqlite3.connect(path, check_same_thread=False,
                                  isolation_level=None)
        self.db.executescript(DDL)
        self.lock, self.clock = threading.Lock(), clock

    def enqueue(self, job_id, request):
        self.db.execute("INSERT OR IGNORE INTO jobs (job_id, request)"
                        " VALUES (?,?)", (job_id, request))

    def lease(self, job_id, owner, seconds=60):
        """Atomic claim: only one worker gets a queued job, or one
        whose lease ran out because its worker died."""
        now = self.clock()
        with self.lock:
            cur = self.db.execute(
                "UPDATE jobs SET status='running', owner=?, "
                "lease_until=?, tries=tries+1 WHERE job_id=? AND "
                "(status='queued' OR (status='running' AND "
                "lease_until < ?))",
                (owner, now + seconds, job_id, now))
        return cur.rowcount == 1

    def finish(self, job_id, status="done"):
        with self.lock:
            self.db.execute("BEGIN")
            self.db.execute("UPDATE jobs SET status=? WHERE job_id=?",
                            (status, job_id))
            self.db.execute("DELETE FROM checkpoints WHERE job_id=?",
                            (job_id,))
            self.db.execute("COMMIT")

    def load(self, job_id):
        row = self.db.execute("SELECT step, state FROM checkpoints "
                              "WHERE job_id=?", (job_id,)).fetchone()
        return (row[0], json.loads(row[1])) if row else (0, None)

    def save_step(self, job_id, step, state, key=None, result=None):
        """One transaction: the step's idempotency record and the
        checkpoint are written together or not at all."""
        with self.lock:
            self.db.execute("BEGIN")
            if key and result is not None:
                self.db.execute("INSERT OR IGNORE INTO idem VALUES "
                                "(?,?)", (key, json.dumps(result)))
            if state is not None:
                self.db.execute("INSERT OR REPLACE INTO checkpoints"
                                " VALUES (?,?,?,?)", (job_id, step,
                                json.dumps(state), self.clock()))
            self.db.execute("COMMIT")

    def seen(self, key):
        row = self.db.execute("SELECT result FROM idem WHERE key=?",
                              (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def dead_letter(self, job_id, error, state):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO dead_letters "
                            "VALUES (?,?,?)",
                            (job_id, error, json.dumps(state)))
        self.finish(job_id, "dead")

    def expire(self, max_age):
        """Drop checkpoints older than max_age seconds."""
        cut = self.clock() - max_age
        return self.db.execute("DELETE FROM checkpoints WHERE "
                               "saved_at < ?", (cut,)).rowcount

    def release(self, job_id):
        """Give the job back to the queue (keep its checkpoint)."""
        with self.lock:
            self.db.execute("UPDATE jobs SET status='queued', "
                            "owner=NULL WHERE job_id=?", (job_id,))
