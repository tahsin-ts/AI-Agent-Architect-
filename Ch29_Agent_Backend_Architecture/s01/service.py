# Q5: the rebuilt service. The API answers at once, a worker does
# the steps, and every step, tool call and approval is in the DB.
import json
import random
import zlib
from api import body_hash, create_run, resume
from data import LIMIT, TENANTS, invoice, open_db, raw
from engine import Crash, recover, tool_key, work
from tools import Tools


class Service:
    name = "Rebuilt service (Q5)"
    escalates = False                   # nobody covers an absence

    def __init__(self, lost=(), hash_fn=body_hash, key_fn=tool_key):
        self.db, self.tools = open_db(), Tools(lost)
        self.payments, self.scanned = self.tools.payments, 0
        self.hash_fn, self.key_fn = hash_fn, key_fn
        self.by_inv = {}                # invoice -> its run ids

    def submit(self, case, key, raw, now):
        code, body = create_run(self.db, case["tenant"], key, raw,
                                now, self.hash_fn)
        if code == 201:
            self.by_inv.setdefault(case["body"]["invoice"], []
                                   ).append(body["run_id"])
        ms = zlib.crc32(f"{key}{now}".encode()) % 60
        return code, body, 0.02 + ms / 1000   # one insert, no model

    def background(self, case, now):
        """The worker pool: take queued runs, one step at a time."""
        for (run_id,) in self.db.execute(
                "SELECT id FROM runs WHERE status = 'queued' "
                "ORDER BY created").fetchall():
            crash = case["crash"] if self.mine(case, run_id) else None
            case["crash"] = None
            try:
                work(self.db, self.tools, run_id, now, crash,
                     self.key_fn)
            except Crash:
                pass                    # the worker died; a sweep
        recover(self.db, self.tools, now, self.key_fn)  # finds it

    def link(self, case):
        """The approval e-mail: run id and version in a GET link."""
        r = self.run(case, "waiting")
        return r and (r["id"], r["version"])

    def approve(self, case, click, now, by):
        ln = self.link(case) if click == 0 else case.get("_link")
        case["_link"] = ln
        if not ln:
            return 409
        return resume(self.db, case["tenant"], ln[0], ln[1],
                      case["decision"], by, now)[0]

    def scan(self, case, now):
        """A mail scanner opens every link: GET acts like a tap."""
        ln = self.link(case)
        if ln and resume(self.db, case["tenant"], ln[0], ln[1],
                         "approve", "scanner", now)[0] == 200:
            self.scanned += 1
            self.background(case, now)

    def restart(self, now):
        recover(self.db, self.tools, now, self.key_fn)

    def mine(self, case, run_id):
        return run_id in self.by_inv.get(case["body"]["invoice"], [])

    def runs(self, case):
        return [self.db.execute("SELECT * FROM runs WHERE id = ?",
                                (i,)).fetchone()
                for i in self.by_inv.get(case["body"]["invoice"], [])]

    def run(self, case, status=None):
        rs = [r for r in self.runs(case)
              if status is None or r["status"] == status]
        return rs[-1] if rs else None

    def outcome(self, case):
        inv = case["body"]["invoice"]
        if inv in self.payments.paid:
            return "paid"
        r = self.run(case)
        if r is None or r["status"] != "done":
            return r and r["status"]
        last = self.db.execute("SELECT output FROM steps WHERE "
                               "run_id = ? ORDER BY n DESC LIMIT 1",
                               (r["id"],)).fetchone()
        return json.loads(last[0])["result"]

    def approvals(self, case):
        return sum(self.db.execute(
            "SELECT COUNT(*) FROM steps WHERE run_id = ? AND action"
            " = 'approve'", (r["id"],)).fetchone()[0]
            for r in self.runs(case))

    def traced(self, p):
        """A payment is traced if a tool call row holds its key and,
        over the limit, a person's approval sits on the same run."""
        keys = [k for k, v in self.payments.by_key.items() if v is p]
        row = keys and self.db.execute(
            "SELECT run_id FROM tool_calls WHERE tool_key = ?",
            (keys[0],)).fetchone()
        if not row:
            return False
        if p["amount"] <= LIMIT:
            return True
        by = [json.loads(o)["by"] for (o,) in self.db.execute(
            "SELECT output FROM steps WHERE run_id = ? AND action = "
            "'approve'", (row[0],))]
        return bool(by) and "scanner" not in by


def pilot_log(seed=29, days=10, per_day=18):
    """The pilot fortnight rebuilt from the logs: 30 accounts, 10
    working days, about 18 invoices an account a day."""
    rng, out, n = random.Random(seed), [], 0
    reser = set(TENANTS[2::10])          # 3 clients re-serialise
    scan = set(TENANTS[5::7])            # 4 mail scanners
    for day in range(days):
        for i in range(per_day * len(TENANTS)):
            t = TENANTS[rng.randrange(len(TENANTS))]
            b = invoice(rng, t, n)
            away = rng.random() < 0.03   # approver on leave
            out.append(dict(
                tenant=t, key=b["invoice"].lower(), body=b,
                raw=raw(b), t=day * 86400.0 + i * 50.0,
                lost=rng.choice([0] * 38 + [1, 2]),
                crash=(rng.choice(["before_tool", "after_tool"]),
                       rng.randint(1, 3)) if rng.random() < 0.02
                else None,
                clicks=2 if rng.random() < 0.25 else 1,
                decision="reject" if rng.random() < 0.08
                else "approve",
                wait_h=rng.uniform(200, 400) if away
                else rng.uniform(0.2, 30),
                restart=i == 0, reser=t in reser,
                scanner=t in scan, reenter=t in reser,
                tool_lost=rng.random() < 0.01))
            n += 1
    return out


def lost_replies(cs):
    """Payment replies the network drops (about 1 in 100)."""
    return {c["body"]["invoice"] for c in cs if c["tool_lost"]}


if __name__ == "__main__":
    from evaluate import cases, score, show
    cs = cases()
    show("Q5, fault set", score(Service(), cs))
    log = pilot_log()
    show("Q5, pilot replay", score(Service(lost_replies(log)), log))
