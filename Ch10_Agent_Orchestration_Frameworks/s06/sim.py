# Step 7: the whole release path on deploy day, on the mocks.
# preflight -> replay gate -> batched migration -> managers answer
# over the following days (8 h typical, 6% away until 96 h).
import json, sys; sys.path.append("../s04")
from minigraph import SqliteSaver
from effects import ERP, Mail, key_for
import po_agent, deploy_sim, store, replay
from po_v2 import build_v2, Ledger
from versioning import VersionedRunner
from release import Release
from compare_designs import answer_hours

def main():
    erp, mail, saver = ERP(), Mail(), SqliteSaver()
    th = deploy_sim.paused_runs(saver, erp, mail)
    v1 = po_agent.build(erp, mail, key_for)
    led = Ledger(deploy_sim.TEAMS)
    v2 = build_v2(erp, mail, led, key_for)
    ops = Mail()
    rel = Release(v1, v2, deploy_sim.MIG, saver, ops)
    db, q = store.load(), store.queries()
    stranded = db.execute(q["stranded_by_release"],
                          {"new": v2.tag}).fetchall()
    print(f"preflight: stranded {stranded} -> {rel.preflight(stranded)}")
    g = replay.gate(deploy_sim.to_cents, replay.recorded())
    print(f"replay gate: {g}")
    m = rel.migrate(th)
    print(f"migration: {m}; graph of every waiting run: "
          f"{sorted({saver.latest(t)['graph'] for t in th})}")
    vr = VersionedRunner([v1, v2], saver, "pin")
    hours = answer_hours(len(th))
    order = sorted(zip(hours, th))
    marks, i, out = [8, 24, 48, 96, 120], 0, {"po": 0, "held": 0}
    for h, t in order:
        while i < len(marks) and h > marks[i]:
            print(f"  after {marks[i]:>3} h: issued {out['po']:>3}, "
                  f"held {out['held']:>2}, waiting "
                  f"{len(th) - out['po'] - out['held']:>3}")
            i += 1
        r = vr.run(t, resume=deploy_sim.YES)
        if r["status"] == "interrupted":
            r = vr.run(t, resume=deploy_sim.YES)
        out["po" if r["state"].get("po") else "held"] += 1
    print(f"  all answered by {max(hours):.0f} h: issued {out['po']}, "
          f"held {out['held']}, ERP POs {len(erp.pos)}, manager asks "
          f"{sum(1 for x, _ in mail.outbox if x == 'manager')}, "
          f"finance mails {sum(1 for x, _ in mail.outbox if x == 'finance')}")
    over = [k for k, v in led.left.items() if v < 0]
    print(f"  teams over budget: {over or 'none'}; left per team $ "
          f"{ {k: v // 100 for k, v in led.left.items()} }")

if __name__ == "__main__":
    main()
