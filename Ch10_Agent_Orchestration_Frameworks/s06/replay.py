# Step 5 Q5 / Step 7: the replay gate on 300 recorded runs from last
# quarter, first with the draft migration, then with the fixed one.
import json, random, sys; sys.path.append("../s04")
from minigraph import Runner, SqliteSaver
from effects import ERP, Mail, key_for
import po_agent, deploy_sim, store
from po_v2 import build_v2, Ledger
from versioning import Migration
from release import Release, outcome

LAST_Q = {t: d * 3 // 4 for t, d in deploy_sim.TEAMS.items()}

def recorded(n=300, seed=8):
    rnd, out, saver = random.Random(seed), [], SqliteSaver()
    erp, mail = ERP(), Mail()
    run = Runner(po_agent.build(erp, mail, key_for), saver).run
    items = [("server", 1, 2), ("laptop", 1, 6), ("monitor", 2, 20),
             ("license", 5, 40)]
    for i in range(n):
        item, lo, hi = rnd.choice(items)
        th = f"rec-{i:03d}"
        d = {"request": f"Order {rnd.randint(lo, hi)} {item}s",
             "team": rnd.randint(1, 8), "requester": "u"}
        answer = {"ok": rnd.random() < 0.9, "by": "j.okafor"}
        r = run(th, d)
        if r["status"] == "interrupted": r = run(th, resume=answer)
        step, g, nxt, st, status = saver.db.execute(
            "SELECT step, graph, next, state, status FROM ckpt WHERE "
            "thread=? AND next='approve' ORDER BY step LIMIT 1",
            (th,)).fetchone()
        cp = dict(step=step, graph=g, next=nxt, state=json.loads(st),
                  status=status)
        out.append((th, cp, answer, outcome(r["state"])))
    return out

def gate(state_fn, recs):
    ledger = Ledger(LAST_Q)
    mig = Migration("purchase_order@1", "purchase_order@2",
                    deploy_sim.NODE_MAP, state_fn)
    rel = Release(None, build_v2(ERP(), Mail(), ledger), mig, None,
                  None)
    def expected(th, v1, got):          # only the new budget rule:
        return got == (False, v1[1], None)  # held before the ask
    return rel.replay_gate(recs, lambda: build_v2(ERP(), Mail(),
                                                  ledger), expected)

def explain(state_fn, recs):
    ledger = Ledger(LAST_Q)
    mig = Migration("a", "b", deploy_sim.NODE_MAP, state_fn)
    kinds = {}
    for th, cp, answer, v1 in recs:
        from versioning import VersionedRunner
        g = build_v2(ERP(), Mail(), ledger)
        node, st = mig.apply(cp["next"], cp["state"])
        s = SqliteSaver()
        s.put(th, cp["step"], g.tag, node, st, "running")
        vr = VersionedRunner([g], s, "pin"); r = vr.run(th)
        if r["status"] == "interrupted": r = vr.run(th, resume=answer)
        got = outcome(r["state"])
        if got == v1: continue
        k = ("held by budget" if got == (False, v1[1], None)
             else "amount differs" if got[1] != v1[1] and got[0]
             else "approval path differs" if got[2] != v1[2]
             else "other")
        if k == "amount differs" and got[2] != v1[2]:
            k = "amount and approval differ"
        kinds[k] = kinds.get(k, 0) + 1
    return kinds

if __name__ == "__main__":
    recs = recorded()
    big = sum(1 for _, cp, _, _ in recs
              if cp["state"]["amount"] > po_agent.LIMIT)
    print(f"recorded runs: {len(recs)}, needed a manager: {big}, "
          f"budgets: last quarter's")
    for name, fn in [("draft migration (no x 100)", store.draft),
                     ("fixed migration", deploy_sim.to_cents)]:
        g = gate(fn, recs)
        print(f"{name:<28} changed {g['changed']:>3}  unexpected "
              f"{g['unexpected']:>3}  ship: {g['ship']}")
        for k, v in sorted(explain(fn, recs).items(),
                           key=lambda kv: -kv[1]):
            print(f"     {k:<28}{v:>4}")
