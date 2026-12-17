# Dry runs for the Scenario 06 listings, one sample input each.
import json, sys; sys.path.append("../s04")
from minigraph import Runner, SqliteSaver
from effects import ERP, Mail, key_for
import po_agent, deploy_sim, store, debug_budget
from po_v2 import build_v2, Ledger
from versioning import VersionedRunner
from release import Release, checks
from restart import restart

YES = deploy_sim.YES
REQ = {"request": "Order 2 servers for the lab", "team": 4,
       "requester": "a.silva"}

def logged(s):
    put = s.put
    def p(th, step, g, nxt, st, status):
        keep = {k: v for k, v in st.items()
                if k not in ("request", "requester")}
        print(f"   save {step} {g} next={nxt} {status} {json.dumps(keep)}")
        put(th, step, g, nxt, st, status)
    s.put = p; return s

def q1():
    print("== Q1: release 2, new request, team 4 has $20,000 left ==")
    erp, mail = ERP(), Mail(); led = Ledger({4: 20000})
    vr = VersionedRunner([build_v2(erp, mail, led, key_for)],
                         logged(SqliteSaver()), "pin")
    print(f"   -> {vr.run('req-5001', REQ)['status']}")
    print(f"   -> {vr.run('req-5001', resume=YES)['status']}; ledger "
          f"left {led.left[4]} cents; outbox {mail.outbox}")

def q2_q3():
    print("== Q2+Q3: one run paused on release 1, three modes ==")
    for mode in ("naive", "pin", "migrate"):
        erp, mail, s = ERP(), Mail(), SqliteSaver()
        v1 = po_agent.build(erp, mail, key_for)
        Runner(v1, s).run("req-4000", REQ)
        cp = s.latest("req-4000")
        v2 = build_v2(erp, mail, Ledger({4: 10000}), key_for)
        vr = VersionedRunner([v1, v2], s, mode, deploy_sim.MIG)
        g, node, st = vr.pick(cp)
        print(f"   {mode:<7} checkpoint {cp['graph']} next={cp['next']}"
              f" -> runs {g.tag} at {node}, amount keys "
              f"{[k for k in st if k.startswith('amount')]}")
        try:
            r = vr.run("req-4000", resume=YES)
            print(f"           result {r['status']}, POs {len(erp.pos)},"
                  f" in_budget {r['state'].get('in_budget')}")
        except Exception as e: print(f"           raises {e!r}")

def q5():
    print("== Q5: migrate 3 runs, batch 2; draft then fix ==")
    for name, fn in (("draft", store.draft), ("fixed", deploy_sim.to_cents)):
        erp, mail, s = ERP(), Mail(), SqliteSaver()
        v1 = po_agent.build(erp, mail, key_for)
        for i in range(3):
            Runner(v1, s).run(f"req-40{i:02d}", dict(REQ, team=1 + i))
        v2 = build_v2(erp, mail, Ledger(deploy_sim.TEAMS), key_for)
        from versioning import Migration
        mig = Migration(v1.tag, v2.tag, deploy_sim.NODE_MAP, fn)
        rel = Release(v1, v2, mig, s, Mail())
        cp = s.latest("req-4000")
        node, after = mig.apply(cp["next"], cp["state"])
        print(f"   {name}: checks -> {checks(cp['state'], node, after, v2)}")
        print(f"   {name}: migrate -> {rel.migrate([f'req-40{i:02d}' for i in range(3)], batch=2)}")
        print(f"   {name}: graphs now {[s.latest(f'req-40{i:02d}')['graph'] for i in range(3)]}")
        if name == "fixed":
            print(f"   rollback req-4000 -> {rel.rollback('req-4000')}")
            vr = VersionedRunner([v1, v2], s, "pin")
            vr.run("req-4001", resume=YES); vr.run("req-4001", resume=YES)
            print(f"   after a PO, rollback req-4001 -> {rel.rollback('req-4001')}")

def d56():
    print("== 5.6: the budget export ==")
    import csv, io
    for line in debug_budget.EXPORT.splitlines()[5:8]:
        print(f"   {line!r:>16} -> csv fields {next(csv.reader([line]))}")

def d57():
    print("== 5.7: restart req-4000 on release 2 ==")
    erp, mail, s = ERP(), Mail(), SqliteSaver()
    Runner(po_agent.build(erp, mail, key_for), s).run("req-4000", REQ)
    vr = VersionedRunner([build_v2(erp, mail, Ledger({4: 230000}),
                                   key_for)], s, "pin")
    print(f"   restart -> {restart(s, 'req-4000', vr, mail)}; old "
          f"status {s.latest('req-4000')['status']}; manager asks "
          f"{sum(1 for t, _ in mail.outbox if t == 'manager')}")

if __name__ == "__main__":
    for f in (q1, q2_q3, q5, d56, d57): f(); print()
