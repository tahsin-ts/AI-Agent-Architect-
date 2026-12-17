# Q4 data: deploy day written to schema.sql. Release 2 ships Friday
# 17:00; Monday 09:00-09:40 resumes fail until a hotfix. Then it is
# checked and migrated in batches of 25; batch 1 used the first draft
# of the migration (amount copied without x 100).
import json, sqlite3, sys; sys.path.append("../s04")
from minigraph import SqliteSaver
from effects import ERP, Mail
import po_agent, deploy_sim
from po_v2 import build_v2, Ledger
from versioning import Migration

def draft(s):                           # the bug: no x 100
    s["amount_cents"] = s.pop("amount"); return s

def other_runs(saver, erp, mail):
    # last week's finished small orders, plus 6 runs whose worker
    # died after issue_po (their last checkpoint says issue_po next)
    from minigraph import Runner
    from crash import dies_once_at, Crash
    for i in range(300):
        Runner(v1_of(erp, mail), saver).run(
            f"req-3{i:03d}", {"request": f"Order {1 + i % 3} laptops",
                              "team": 1 + i % 8, "requester": "u"})
    for i in range(6):
        try:
            Runner(v1_of(erp, mail), saver, dies_once_at("price")).run(
                f"req-39{i:02d}", {"request": "Order 2 monitors",
                                   "team": 2, "requester": "u"})
        except Crash: pass

def v1_of(erp, mail): return po_agent.build(erp, mail)

def load():
    db = sqlite3.connect(":memory:")
    db.executescript(open("schema.sql").read())
    erp, mail, saver = ERP(), Mail(), SqliteSaver()
    threads = deploy_sim.paused_runs(saver, erp, mail)
    v1 = po_agent.build(erp, mail)
    v2 = build_v2(erp, mail, Ledger(deploy_sim.TEAMS))
    for g, t in ((v1, -86400.0), (v2, 0.0)):
        db.execute("INSERT INTO graph_version VALUES(?,?,?)",
                   (g.tag, json.dumps(list(g.nodes)), t))
    done = other_runs(saver, erp, mail)
    for th, step, g, nxt, st, status in saver.db.execute(
            "SELECT * FROM ckpt"):
        db.execute("INSERT INTO checkpoint VALUES(?,?,?,?,?,?,?)",
                   (th, step, g, nxt, status, st, -3600.0))
    for i, th in enumerate(threads[:37]):  # Monday 09:00-09:40
        db.execute("INSERT INTO resume_error VALUES(?,?,?,?,?)",
                   (th, v2.tag, "approve", "KeyError('approve')",
                    60.0 + i * 64))
    for i, th in enumerate(threads):
        mig = deploy_sim.MIG if i >= 25 else Migration(
            v1.tag, v2.tag, deploy_sim.NODE_MAP, draft)
        cp = saver.latest(th)
        node, after = mig.apply(cp["next"], cp["state"])
        db.execute("INSERT INTO migration_audit VALUES"
                   "(?,?,?,?,?,?,?,?,?)",
                   (th, i // 25 + 1, v1.tag, v2.tag, cp["next"], node,
                    json.dumps(cp["state"]), json.dumps(after),
                    3600.0 + i))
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
    for name, sql in q.items():
        cur = db.execute(sql, {"new": "purchase_order@2"})
        rows, cols = cur.fetchall(), [c[0] for c in cur.description]
        print(f"-- {name}: {len(rows)} rows")
        print("  ".join(f"{c:>14}" for c in cols))
        for r in rows[:9]:
            print("  ".join(f"{str(v):>14}" for v in r))
        print()
