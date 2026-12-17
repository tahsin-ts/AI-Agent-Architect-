"""Q5b. Durable state for a research job in SQLite: documents are
saved once (URL + content hash), a job is leased to one worker,
and a brief is published once per version."""
import hashlib, json, sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS doc(
  url TEXT PRIMARY KEY, sha TEXT NOT NULL, job TEXT NOT NULL,
  body TEXT NOT NULL, flagged INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS job(
  id TEXT PRIMARY KEY, state TEXT NOT NULL DEFAULT 'queued'
    CHECK (state IN ('queued','running','done','failed')),
  owner TEXT, lease_until REAL NOT NULL DEFAULT 0,
  searches INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS brief(
  key TEXT PRIMARY KEY, job TEXT NOT NULL, lines TEXT NOT NULL);
"""

class Store:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.executescript(SCHEMA)

    def lease(self, job, worker, now, ttl=120):
        """Take the job if nobody holds a live lease on it."""
        self.db.execute("INSERT OR IGNORE INTO job(id) VALUES (?)",
                        (job,))
        cur = self.db.execute(
            "UPDATE job SET owner=?, lease_until=?, state='running' "
            "WHERE id=? AND state!='done' AND "
            "(owner IS NULL OR owner=? OR lease_until<?)",
            (worker, now + ttl, job, worker, now))
        return cur.rowcount == 1

    def state(self, job):
        row = self.db.execute("SELECT state FROM job WHERE id=?",
                              (job,)).fetchone()
        return row[0] if row else None

    def save_doc(self, job, url, body, flagged):
        """Same URL and same content: no new row (idempotent)."""
        sha = hashlib.sha256(body.encode()).hexdigest()[:16]
        cur = self.db.execute(
            "INSERT INTO doc VALUES (?,?,?,?,?) ON CONFLICT(url) DO "
            "UPDATE SET sha=excluded.sha, body=excluded.body "
            "WHERE doc.sha != excluded.sha",
            (url, sha, job, body, int(flagged)))
        return cur.rowcount            # 1 = new or changed, 0 = same

    def fetched(self, job):
        return {r[0] for r in self.db.execute(
            "SELECT url FROM doc WHERE job=?", (job,))}

    def publish(self, job, version, lines):
        """Publish once: a second call with the same key is a no-op."""
        key = f"{job}:v{version}"
        cur = self.db.execute(
            "INSERT OR IGNORE INTO brief VALUES (?,?,?)",
            (key, job, json.dumps(lines)))
        if cur.rowcount:
            self.db.execute("UPDATE job SET state='done' WHERE id=?",
                            (job,))
        return key, bool(cur.rowcount)
