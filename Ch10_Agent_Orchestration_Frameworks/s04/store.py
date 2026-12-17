# Q4 data: the pilot week under design B (checkpointer, no keys),
# on a simulated clock, written to schema.sql; then the four queries.
import json, random, re, sqlite3
from minigraph import Runner, SqliteSaver
from effects import ERP, Mail, no_key
import po_agent, sim
from crash import Crash

DAY = 86400.0
NOW = 7 * DAY

def load():
    db = sqlite3.connect(":memory:")
    db.executescript(open("schema.sql").read())
    clock, current = [0.0], [None]
    class TimedSaver(SqliteSaver):
        def put(self, thread, step, graph, nxt, state, status):
            super().put(thread, step, graph, nxt, state, status)
            db.execute("INSERT OR REPLACE INTO checkpoint VALUES"
                       "(?,?,?,?,?,?,?)", (thread, step, graph, nxt,
                       status, json.dumps(state), clock[0]))
            if status == "interrupted":
                db.execute("INSERT INTO node_run VALUES(?,?,?,?)",
                           (thread, nxt, clock[0], "paused"))
    class TimedERP(ERP):
        def create_po(self, *a, **k):
            po = super().create_po(*a, **k)
            self.pos[-1]["t"] = clock[0]
            self.pos[-1]["request"] = current[0]
            return po
    erp, mail, rnd = TimedERP(), Mail(), random.Random(11)
    yes = {"ok": True, "by": "manager"}
    for i, (thread, text, crash_at) in enumerate(sim.requests()):
        t0 = i * NOW * 0.9 / 200
        current[0] = thread
        hit = [False]
        def fault(node, thread=thread, crash_at=crash_at, hit=hit):
            clock[0] += 2.0
            crashed = node == crash_at and not hit[0]
            db.execute("INSERT INTO node_run VALUES(?,?,?,?)",
                       (thread, node, clock[0],
                        "crashed" if crashed else "ok"))
            if crashed:
                hit[0] = True; raise Crash(node)
        run = Runner(po_agent.build(erp, mail, no_key), TimedSaver(),
                     fault).run
        def retry(job):
            for _ in range(5):
                try: return job()
                except Crash: clock[0] += 30.0   # queue redelivers
        clock[0] = t0
        r = retry(lambda: run(thread, {"request": text}))
        if r["status"] != "interrupted": continue
        away = rnd.random() < 0.06               # manager on leave
        clock[0] = t0 + rnd.expovariate(1 / (8 * 3600))
        if not away and clock[0] < NOW:
            retry(lambda: run(thread, resume=yes))
    for p in erp.pos:
        db.execute("INSERT INTO erp_po VALUES(?,?,?,?,?,?,?)",
                   (p["po"], p["request"], p["vendor"], p["item"], p["qty"],
                    p["amount"], p["t"]))
    return db

def queries():
    out, name = {}, None
    for line in open("queries.sql"):
        if line.startswith("-- name:"):
            name = line.split(":", 1)[1].strip(); out[name] = ""
        elif name: out[name] += line
    return out

if __name__ == "__main__":
    db, q = load(), queries()
    n = db.execute("SELECT COUNT(*) FROM checkpoint").fetchone()[0]
    print(f"pilot week, design B: {n} checkpoint rows, "
          f"{db.execute('SELECT COUNT(*) FROM node_run').fetchone()[0]}"
          f" node runs, {db.execute('SELECT COUNT(*) FROM erp_po').fetchone()[0]} POs")
    for name, sql in q.items():
        cur = db.execute(sql, {"now": NOW})
        rows = cur.fetchall()
        cols = [c[0] for c in cur.description]
        print(f"\n-- {name}: {len(rows)} rows")
        print("  ".join(f"{c:>10}" for c in cols))
        for r in rows[:6]:
            print("  ".join(f"{str(v):>10}" for v in r))
        if len(rows) > 6: print(f"  ... {len(rows) - 6} more")
