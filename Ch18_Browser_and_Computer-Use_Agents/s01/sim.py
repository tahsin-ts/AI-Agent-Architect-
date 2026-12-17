# One simulated week: 900 pickup jobs on 40 carrier portals, four designs, every run executed
# in the mini browser. Portal shapes and weights are assumptions; outcomes are measured.
import random, json
from minibrowser import Browser, Server
from pages import page
from naive_bot import naive
from heal_bot import healed
import agent, prod_agent

SHAPES = [("v1", 20), ("v2", 6), ("v3", 5), ("v4", 1), ("dmy", 2), ("spinner", 2),
          ("login", 1), ("slowconf", 2), ("dup", 1)]          # portals per shape, 40 in all
DESIGNS = {"today": lambda b, j: naive(b, j), "healing": lambda b, j: healed(b, j),
           "grounded": lambda b, j: agent.book_pickup(b, j, []),
           "production": lambda b, j: prod_agent.book_pickup(b, j, [])}

def portals():
    out = []
    for shape, n in SHAPES:
        out += [shape] * n
    return out

def outcome(st, detail, srv, job, pre):
    mine = [r for r, ref in srv.bookings if ref == job["ref"]]
    new = len(mine) - pre
    if any(l.startswith("CANCELLED") for l in srv.log): return "wrong_action"
    if len(mine) > 1: return "double_booked"
    if st == "ok" and new + pre == 1 and mine[0] in detail: return "booked_ok"
    if new and st != "ok": return "booked_unconfirmed"
    if st == "stopped": return "stopped"
    if st == "unconfirmed": return "unconfirmed"
    return "failed"

def week(seed=7, jobs=900):
    rng, ps, rows = random.Random(seed), portals(), []
    for i in range(jobs):
        pid = rng.randrange(len(ps)); shape = ps[pid]
        delay = rng.randint(200, 2500)
        job = {"date": "2026-05-16", "pallets": rng.randint(1, 26), "ref": f"TW-{90000 + i}"}
        for d, fn in DESIGNS.items():
            v = shape
            srv = Server()
            pre = 0
            if shape == "dup":
                srv.bookings.append(("BF-10000", job["ref"])); pre = 1
            b = Browser(page(v, delay=delay if v in ("v1", "v2", "dup") else 400, server=srv), srv,
                        render=lambda s, v=v: page(v, server=s))
            try:
                st, detail = fn(b, job)
            except Exception as e:
                st, detail = "error", type(e).__name__
            oc = outcome(st, detail, srv, job, pre)
            reason = ""
            if st in ("stopped", "unconfirmed", "error", "failed"):
                head, _, tail = detail.partition(": ")
                reason = tail if head.endswith("Error") else detail.split(":")[0]
            rows.append({"job": i, "portal": pid + 1, "shape": shape, "design": d, "status": st,
                         "outcome": oc, "reason": reason[:40], "seconds": b.now / 1000})
    return rows

if __name__ == "__main__":
    rows = week()
    json.dump(rows, open("out/week.json", "w"))
    from collections import Counter
    for d in DESIGNS:
        c = Counter(r["outcome"] for r in rows if r["design"] == d)
        print(f"{d:<11}", dict(sorted(c.items())))
