# 5.8: the alternative. Each run is an append-only list of events;
# its state is rebuilt by reading them in order. Same fixes as Q6.
import json
import sqlite3
import time
import zlib
from mock_model import next_action
from prod import ESCALATE_H, canon_hash, stable_key
from tools import ToolTimeout, Tools

SCHEMA = """
CREATE TABLE events (run_id TEXT, seq INTEGER, type TEXT,
  data TEXT, at REAL, PRIMARY KEY (run_id, seq));
CREATE TABLE keys (tenant TEXT, key TEXT, hash TEXT, run_id TEXT,
  PRIMARY KEY (tenant, key));
"""


class Events:
    name = "Event log (5.8)"
    escalates = True

    def __init__(self, lost=()):
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        self.db.executescript(SCHEMA)
        self.tools = Tools(lost)
        self.payments, self.scanned, self.by_inv = \
            self.tools.payments, 0, {}
        self.open = set()                # runs a worker should take

    def append(self, run_id, seq, typ, data, now):
        """Write event number seq; fails if someone wrote it first."""
        try:
            self.db.execute("INSERT INTO events VALUES (?,?,?,?,?)",
                            (run_id, seq, typ, json.dumps(data), now))
            return True
        except sqlite3.IntegrityError:
            return False

    def state(self, run_id):
        """Fold the events into the run's current state."""
        s = dict(seq=0, status="queued", steps=[], appr=[], at=0)
        for seq, typ, data, at in self.db.execute(
                "SELECT seq, type, data, at FROM events WHERE "
                "run_id = ? ORDER BY seq", (run_id,)):
            d, s["seq"] = json.loads(data), seq
            if typ == "created":
                s.update(input=d, tenant=d.pop("_tenant"))
            elif typ == "step":
                s["steps"].append(d)
                if d["action"] == "finish":
                    s["status"] = "done"
            elif typ == "waiting":
                s.update(status="waiting", at=at)
            elif typ == "approved":
                s["steps"].append(dict(action="approve", output=d))
                s.update(status="queued")
                s["appr"].append(d["by"])
        return s

    def submit(self, case, key, raw, now):
        run_id = f"run_{len(self.by_inv) + 1:06d}"
        h, t = canon_hash(raw), case["tenant"]
        took = self.db.execute("INSERT OR IGNORE INTO keys VALUES "
                               "(?,?,?,?)", (t, key, h, run_id))
        ms = zlib.crc32(f"{key}{now}".encode()) % 60 / 1000
        if took.rowcount == 1:
            body = dict(json.loads(raw), _tenant=t)
            self.append(run_id, 1, "created", body, now)
            self.by_inv.setdefault(case["body"]["invoice"], []
                                   ).append(run_id)
            self.open.add(run_id)
            return 201, dict(run_id=run_id), 0.02 + ms
        held = self.db.execute("SELECT hash, run_id FROM keys WHERE "
                               "tenant=? AND key=?", (t, key)
                               ).fetchone()
        code = 200 if held[0] == h else 409
        return code, dict(run_id=held[1]), 0.02 + ms

    def work(self, run_id, now, crash=None):
        s, n = self.state(run_id), 0
        while s["status"] == "queued":
            n += 1
            act = next_action(s["input"], s["steps"])
            if act["action"] == "approve":
                self.append(run_id, s["seq"] + 1, "waiting", {}, now)
                return
            out = act.get("out")
            if "tool" in act:
                key = stable_key(None, run_id, len(s["steps"]) + 1)
                if crash == ("before_tool", n):
                    return               # died: no event written
                try:
                    out = self.tools.call(act["tool"], key,
                                          act["args"])
                except ToolTimeout:
                    continue             # same key next time
                if crash == ("after_tool", n):
                    return
                out = dict(out, _key=key)
            self.append(run_id, s["seq"] + 1, "step",
                        dict(action=act["action"], output=out), now)
            s = self.state(run_id)

    def background(self, case, now):
        for r in sorted(self.open):      # runs not done or waiting
            crash = case["crash"] if r in self.by_inv.get(
                case["body"]["invoice"], []) else None
            case["crash"] = None
            self.work(r, now, crash)
            self.work(r, now)            # the next worker resumes
            if self.state(r)["status"] != "queued":
                self.open.discard(r)

    def restart(self, now):
        """The open set is rebuilt from the log after a deploy."""
        self.open = {r for rs in self.by_inv.values() for r in rs
                     if self.state(r)["status"] == "queued"}

    def run(self, case):
        rs = self.by_inv.get(case["body"]["invoice"], [])
        return rs[-1] if rs else None

    def approve(self, case, click, now, by):
        r = self.run(case)
        s = self.state(r) if r else None
        if not s or s["status"] != "waiting":
            return 409
        who = "backup" if now - s["at"] >= ESCALATE_H * 3600 \
            else "approver"
        ok = self.append(r, s["seq"] + 1, "approved", dict(
            decision=case["decision"], by=f"{by}:{who}"), now)
        if ok:
            self.open.add(r)
        return 200 if ok else 409

    def scan(self, case, now):
        return 200                       # GET shows the page only

    def outcome(self, case):
        if case["body"]["invoice"] in self.payments.paid:
            return "paid"
        r = self.run(case)
        if r is None:
            return None
        s = self.state(r)
        if s["status"] != "done":
            return s["status"]
        return s["steps"][-1]["output"]["result"]

    def approvals(self, case):
        return sum(len(self.state(r)["appr"])
                   for r in self.by_inv.get(case["body"]["invoice"],
                                            []))

    def traced(self, p):
        key = [k for k, v in self.payments.by_key.items() if v is p]
        return bool(key) and self.db.execute(
            "SELECT COUNT(*) FROM events WHERE data LIKE ?",
            (f'%"_key": "{key[0]}"%',)).fetchone()[0] > 0


if __name__ == "__main__":
    from evaluate import cases, score, show
    d = Events()
    show("Event log, fault set", score(d, cases()))
    n = d.db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    print(f"events stored: {n} for {len(d.by_inv)} invoices")
    r = d.by_inv[next(iter(d.by_inv))][0]
    for k in (1, 1000):
        t0 = time.perf_counter()
        for _ in range(k):
            d.state(r)
        ms = (time.perf_counter() - t0) / k * 1000
    print(f"rebuild one run's state: {ms:.3f} ms [M]")
    t0 = time.perf_counter()
    waiting = sum(d.state(r)["status"] == "waiting"
                  for rs in d.by_inv.values() for r in rs)
    ms = (time.perf_counter() - t0) * 1000
    print(f"'how many runs wait for a person?' {waiting}, by folding"
          f" every run: {ms:.1f} ms [M]")
