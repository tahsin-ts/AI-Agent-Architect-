# Dry runs for the Step 5 listings: one sample input each, traced on
# the mocks. Every value printed here is what the dry-run tables show.
import json
from minigraph import Runner, SqliteSaver
from effects import ERP, Mail, key_for, no_key
from prod_runner import ProdRunner
from lookup import LaggyERP, issue_po_lookup
import po_agent, crash

YES = {"ok": True, "by": "j.okafor"}

def trace_saver():
    s = SqliteSaver()
    put = s.put
    def logged(thread, step, graph, nxt, state, status):
        keep = {k: v for k, v in state.items() if k != "request"}
        print(f"   save step {step}: next={nxt} status={status} "
              f"state={json.dumps(keep)}")
        put(thread, step, graph, nxt, state, status)
    s.put = logged
    return s

def q1_q2():
    print("== Q1+Q2: 'Order 2 servers for the lab', thread req-0417 ==")
    erp, mail = ERP(), Mail()
    run = Runner(po_agent.build(erp, mail), trace_saver()).run
    r = run("req-0417", {"request": "Order 2 servers for the lab"})
    print(f"   returned {r['status']} at {r['node']} payload "
          f"{r['payload']}; outbox {mail.outbox}")
    print(" resume with", YES)
    r = run("req-0417", resume=YES)
    print(f"   returned {r['status']}; POs {[p['po'] for p in erp.pos]};"
          f" outbox {mail.outbox}")

def q3():
    print("== Q3: same run with keys, worker dies after issue_po ==")
    erp, mail = ERP(), Mail()
    g = po_agent.build(erp, mail, key_for)
    run = Runner(g, SqliteSaver(), crash.dies_once_at("issue_po")).run
    run("req-0417", {"request": "Order 2 servers for the lab"})
    try: run("req-0417", resume=YES)
    except crash.Crash: print("   crash after issue_po returned "
                              f"{erp.pos[-1]['po']} (not saved)")
    run("req-0417", resume=YES)
    print(f"   retry: create_po called {erp.calls} times, POs "
          f"{[p['po'] for p in erp.pos]}, keys {list(erp.by_key)}")
    print(f"   manager mails {sum(t == 'manager' for t, _ in mail.outbox)}"
          f", vendor mails {sum(t == 'Fabrikam' for t, _ in mail.outbox)}"
          f", dropped repeats: Mail.seen={sorted(mail.seen)}")

def q5():
    print("== Q5: production decide() on req-0700 ==")
    erp, mail, t = ERP(), Mail(), [0.0]
    app = {"lab": ["j.okafor", "r.chen"], "backup": ["finance.ops"]}
    p = ProdRunner(po_agent.build(erp, mail, key_for), mail, app,
                   lambda: t[0])
    d = {"request": "Order 2 servers for the lab", "team": "lab",
         "requester": "a.silva"}
    print(f"   run -> {p.run('req-0700', d)}; latest step "
          f"{p.latest('req-0700')['step']}")
    for dec in [{"id": "d-1", "ok": True, "by": "a.silva"},
                {"id": "d-2", "ok": True, "by": "j.okafor"},
                {"id": "d-2", "ok": True, "by": "j.okafor"},
                {"id": "d-3", "ok": False, "by": "r.chen"}]:
        print(f"   decide {dec} -> {p.decide('req-0700', dec)}")
    print(f"   POs {[x['po'] for x in erp.pos]}; steps "
          f"{[r[0] for r in p.db.execute('SELECT step, status FROM ckpt')]}")
    t2 = [0.0]
    p2 = ProdRunner(po_agent.build(ERP(), Mail(), key_for), Mail(),
                    app, lambda: t2[0])
    p2.run("req-0702", dict(d))
    for h in (47, 49, 97, 337):
        t2[0] = h * 3600; p2.tick()
        cp = p2.latest("req-0702")
        print(f"   tick at {h} h: status {cp['status']}, extra "
              f"{cp['state'].get('extra')}, mails "
              f"{[x[1] for x in p2.mail.outbox]}")

def alt():
    print("== 5.7 lookup-first, req-3001, index lag 60 s ==")
    erp = LaggyERP(lag=60)
    s = {"vendor": "Fabrikam", "amount": 15800}
    for now in (0, 30, 90):
        print(f"   t={now:>3} s -> {issue_po_lookup(erp, 'req-3001', s, now)}"
              f"  ERP calls so far {erp.calls}")

def q4():
    print("== Q4: ran_again and duplicate_pos on a few rows ==")
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.executescript(open("schema.sql").read())
    db.executemany("INSERT INTO node_run VALUES(?,?,?,?)", [
        ("req-1", "approve", 0, "paused"), ("req-1", "approve", 9, "ok"),
        ("req-1", "issue_po", 10, "crashed"),
        ("req-1", "issue_po", 40, "ok"), ("req-2", "approve", 5, "ok")])
    db.executemany("INSERT INTO erp_po VALUES(?,?,?,?,?,?,?)", [
        ("PO-1000", "req-1", "Fabrikam", "server", 2, 15800, 10),
        ("PO-1001", "req-1", "Fabrikam", "server", 2, 15800, 40),
        ("PO-1002", "req-2", "Contoso", "license", 3, 285, 6)])
    qs = {}
    for part in open("queries.sql").read().split("-- name: ")[1:]:
        name, sql = part.split("\n", 1); qs[name.strip()] = sql
    for name in ("ran_again", "duplicate_pos"):
        print(f"   {name}: {db.execute(qs[name]).fetchall()}")
    try:
        db.execute("INSERT INTO checkpoint VALUES('t',1,'g','n',"
                   "'paused','{}',0)")
    except sqlite3.IntegrityError as e:
        print(f"   status 'paused' -> {e}")

if __name__ == "__main__":
    for f in (q1_q2, q3, q4, q5, alt): f(); print()
