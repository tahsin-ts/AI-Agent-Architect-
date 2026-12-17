"""Q5b. Release a gated change: lease the device, check the base has
not moved, save a rollback point, push with the change id as the
idempotency key, run post-checks, roll back on any failure. Every
state lives in SQLite, so another worker can finish a crashed run."""
import sqlite3, threading, time
from netcfg import parse, config_hash, acl_entries, first_match
from guards import Transient, Retry, Breaker, with_timeout

DDL = """
CREATE TABLE IF NOT EXISTS changes (
  change_id TEXT PRIMARY KEY, device TEXT NOT NULL,
  intent TEXT NOT NULL, base_hash TEXT NOT NULL,
  candidate TEXT NOT NULL, rollback TEXT,
  state TEXT NOT NULL DEFAULT 'approved' CHECK (state IN
    ('approved','pushing','done','stale','rolled_back','failed')));
CREATE TABLE IF NOT EXISTS device_locks (
  device TEXT PRIMARY KEY, owner TEXT, lease_until REAL);
CREATE TABLE IF NOT EXISTS events (
  change_id TEXT, at REAL, what TEXT);
"""

class Release:
    def __init__(self, path=":memory:", clock=time.time, retry=None,
                 breaker=None, log=print):
        self.db = sqlite3.connect(path, check_same_thread=False,
                                  isolation_level=None)
        self.db.executescript(DDL)
        self.mu, self.clock, self.log = threading.Lock(), clock, log
        self.retry = retry or Retry()
        self.breaker = breaker or Breaker()

    def event(self, cid, what):
        self.db.execute("INSERT INTO events VALUES (?,?,?)",
                        (cid, self.clock(), what))
        self.log(f"{cid} {what}")

    def submit(self, cid, device, intent, base_hash, candidate):
        self.db.execute("INSERT OR IGNORE INTO changes (change_id,"
                        " device, intent, base_hash, candidate)"
                        " VALUES (?,?,?,?,?)", (cid, device, intent,
                                                base_hash, candidate))

    def lease(self, device, owner, seconds=300):
        """One change per device at a time; a dead worker's lease
        runs out and the next worker takes over."""
        now = self.clock()
        with self.mu:
            self.db.execute("INSERT OR IGNORE INTO device_locks "
                            "VALUES (?, NULL, 0)", (device,))
            cur = self.db.execute(
                "UPDATE device_locks SET owner=?, lease_until=? "
                "WHERE device=? AND (owner IS NULL OR owner=? OR "
                "lease_until < ?)",
                (owner, now + seconds, device, owner, now))
        return cur.rowcount == 1

    def unlock(self, device, owner):
        self.db.execute("UPDATE device_locks SET owner=NULL WHERE "
                        "device=? AND owner=?", (device, owner))

    def state(self, cid, new=None, rollback=None):
        if new:
            self.db.execute("UPDATE changes SET state=?, rollback="
                            "COALESCE(?, rollback) WHERE change_id=?",
                            (new, rollback, cid))
        return self.db.execute("SELECT * FROM changes WHERE "
                               "change_id=?", (cid,)).fetchone()

    def push(self, dev, key, text):
        once = lambda: with_timeout(lambda: dev.push(key, text), 30)
        return self.retry.run(lambda: self.breaker.call(once))

    def release(self, cid, dev, owner, tests=()):
        row = self.state(cid)
        cid, device, intent, base, cand, rb, st = row
        if st in ("done", "rolled_back", "stale"):
            return st                                 # already settled
        if not self.lease(device, owner):
            return "busy"
        try:
            now_text, now_hash = dev.get()
            want = config_hash(parse(cand))
            if st == "approved":
                if now_hash != base:                  # base moved
                    self.event(cid, f"stale: base {base}, device "
                               f"{now_hash}; re-gate on fresh config")
                    return self.state(cid, "stale")[6]
                self.state(cid, "pushing", rollback=now_text)
                rb = now_text
            elif now_hash == want:
                self.event(cid, "resume: push already on the device")
            self.event(cid, f"push key={cid}")
            got, waits = self.push(dev, cid, cand)
            if waits:
                self.event(cid, f"retried after {waits} s, same key")
            problems = post_checks(dev, got, want, tests)
            if not problems:
                self.event(cid, "post-checks passed")
                return self.state(cid, "done")[6]
            self.event(cid, "post-check failed: " + "; ".join(problems))
            self.push(dev, "rb:" + cid, rb)  # own key: safe to repeat
            if not dev.ping_mgmt():          # still cut off: escalate
                self.event(cid, "rollback sent, device silent: page")
                return self.state(cid, "failed")[6]
            self.event(cid, "rolled back to the saved config")
            return self.state(cid, "rolled_back")[6]
        except Transient as e:
            self.event(cid, f"push not confirmed ({e}); will retry")
            return "retry_later"
        finally:
            self.unlock(device, owner)

def post_checks(dev, got_hash, want_hash, tests):
    """After the push: is the device reachable, does it hold exactly
    the candidate, and does it now do what the intent asked?"""
    cfg, out = parse(dev.running), []
    if not dev.ping_mgmt():
        out.append("management address does not answer")
    if "ip route 0.0.0.0/0 10.47.0.1" not in cfg:
        out.append("default route missing")
    if got_hash != want_hash:
        out.append(f"device holds {got_hash}, expected {want_hash}")
    for name, proto, src, dst, port, want in tests:
        act, _ = first_match(acl_entries(cfg, name), proto, src, dst,
                             port)
        if act != want:
            out.append(f"{proto} {src}->{dst}:{port} is {act}")
    return out
