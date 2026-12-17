# Step 5.5: five release incidents, first approach (migrate in one
# loop, no checks) against the production Release (Q5).
import json, sys; sys.path.append("../s04")
from minigraph import Runner, SqliteSaver
from effects import ERP, Mail, key_for
import po_agent, deploy_sim, store
from po_v2 import build_v2, Ledger
from versioning import Migration, VersionedRunner
from release import Release, Fenced

YES = {"ok": True, "by": "j.okafor"}

def world(state_fn=deploy_sim.to_cents, node_map=deploy_sim.NODE_MAP):
    erp, mail, saver = ERP(), Mail(), SqliteSaver()
    threads = deploy_sim.paused_runs(saver, erp, mail)
    ledger = Ledger(deploy_sim.TEAMS)
    v1 = po_agent.build(erp, mail, key_for)
    v2 = build_v2(erp, mail, ledger, key_for)
    mig = Migration(v1.tag, v2.tag, node_map, state_fn)
    ops = Mail()
    return erp, mail, saver, threads, v1, v2, mig, Release(
        v1, v2, mig, saver, ops), ops

def naive_migrate(saver, threads, mig, v2):
    done = 0
    for th in threads:                  # one loop, no checks
        cp = saver.latest(th)
        node, st = mig.apply(cp["next"], cp["state"])
        saver.put(th, cp["step"] + 1, v2.tag, node, st, cp["status"])
        done += 1
    return done

def no_mapping():
    print("1. NO MAPPING: 3 runs started on hotfix 1.1 wait at "
          "legal_review, a node release 2 does not have")
    for first in (True, False):
        erp, mail, saver, th, v1, v2, mig, rel, ops = world()
        for t in th[100:103]:
            cp = saver.latest(t)
            saver.put(t, cp["step"] + 1, v1.tag, "legal_review",
                      cp["state"], "interrupted")
        if first:
            try: n = naive_migrate(saver, th, mig, v2)
            except LookupError as e:
                n = sum(saver.latest(t)["graph"] == v2.tag for t in th)
                print(f"   first: job stopped ({e}); migrated {n}, "
                      f"left on release 1: {len(th) - n}")
        else:
            r = rel.migrate(th)
            print(f"   production: migrated {r['migrated']}, held "
                  f"{r['held']}, ops told: {len(ops.outbox)}")

def bad_batch():
    print("2. BAD MIGRATION: the draft copies dollars into "
          "amount_cents")
    erp, mail, saver, th, v1, v2, mig, rel, ops = world(store.draft)
    n = naive_migrate(saver, th, mig, v2)
    vr = VersionedRunner([v1, v2], saver, "migrate", mig)
    for t in th:
        r = vr.run(t, resume=YES)
        if r["status"] == "interrupted": vr.run(t, resume=YES)
    auto = sum(1 for p in erp.pos)
    print(f"   first: migrated {n}, then POs issued {auto}, all "
          f"auto-approved at 1/100 of the price")
    erp, mail, saver, th, v1, v2, mig, rel, ops = world(store.draft)
    r = rel.migrate(th)
    print(f"   production: migrated {r['migrated']}, halted at batch "
          f"{r['halted_at'][0]} on {r['halted_at'][1]} "
          f"({', '.join(r['halted_at'][2])}), POs issued {len(erp.pos)}")

def rollback():
    print("3. ROLLBACK: a wrong budget is found after 120 runs "
          "resumed on release 2")
    erp, mail, saver, th, v1, v2, mig, rel, ops = world()
    rel.migrate(th)
    vr = VersionedRunner([v1, v2], saver, "pin")
    for t in th[:120]:
        r = vr.run(t, resume=YES)
        if r["status"] == "interrupted": vr.run(t, resume=YES)
    issued = len(erp.pos)
    res = [rel.rollback(t) for t in th]
    back = res.count("rolled back")
    print(f"   first: no saved copies, so all {len(th) - 120} waiting "
          f"runs stay on release 2")
    print(f"   production: rolled back {back} (92 waiting + "
          f"{back - (len(th) - 120)} held), too late {len(th) - back}"
          f" (POs issued under release 2: {issued})")

def old_worker():
    print("4. OLD WORKER: one release-1 pod keeps taking new requests "
          "for 25 minutes after the cutover")
    erp, mail, saver, th, v1, v2, mig, rel, ops = world()
    req = {"request": "Order 3 servers", "team": 4, "requester": "u4"}
    started = 0
    for i in range(14):
        Runner(v1, saver).run(f"late-{i}", req); started += 1
    print(f"   first: {started} new runs on release 1, none budget "
          f"checked")
    refused = 0
    for i in range(14):
        try: rel.start(v1.tag, f"late-{i}", req, Runner(v1, saver))
        except Fenced: refused += 1
    print(f"   production: {refused} refused at the fence, requeued "
          f"for release-2 workers")

def preflight():
    print("5. SECOND RENAME: release 2.1 also renames issue_po to "
          "create_po; 6 runs wait just before it")
    nm = {k: v for k, v in deploy_sim.NODE_MAP.items()
          if k != "issue_po"}
    erp, mail, saver, th, v1, v2, mig, rel, ops = world(node_map=nm)
    stranded = [("purchase_order@1", "approve", 212),
                ("purchase_order@1", "issue_po", 6)]
    print(f"   first: no check, 6 runs fail on resume")
    print(f"   production: preflight -> {rel.preflight(stranded)}")

if __name__ == "__main__":
    for f in (no_mapping, bad_batch, rollback, old_worker, preflight):
        f(); print()
