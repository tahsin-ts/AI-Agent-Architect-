# Q3: deploy day. 212 runs of release 1 are paused at "approve" when
# release 2 goes out. Each manager then answers yes. Three runners.
import random, sys; sys.path.append("../s04")
from minigraph import Runner, SqliteSaver
from effects import ERP, Mail, key_for
import po_agent
from po_v2 import build_v2, Ledger
from versioning import VersionedRunner, Migration

TEAMS = {1: 260000, 2: 185000, 3: 400000, 4: 230000, 5: 270000,
         6: 300000, 7: 165000, 8: 255000}  # dollars left this quarter
ITEMS = [("server", 1, 3), ("laptop", 4, 9), ("monitor", 17, 30)]
YES = {"ok": True, "by": "j.okafor"}

NODE_MAP = {"extract": "extract", "price": "price",
            "approve": "budget_check", "issue_po": "issue_po",
            "notify": "notify"}
def to_cents(s):
    s["amount_cents"] = s.pop("amount") * 100
    return s
MIG = Migration("purchase_order@1", "purchase_order@2", NODE_MAP,
                to_cents)

def paused_runs(saver, erp, mail, n=212, seed=21):
    rnd = random.Random(seed)
    run = Runner(po_agent.build(erp, mail, key_for), saver).run
    threads = []
    while len(threads) < n:
        item, lo, hi = rnd.choice(ITEMS)
        qty, team = rnd.randint(lo, hi), rnd.randint(1, 8)
        if CATALOG_PRICE(item) * qty <= po_agent.LIMIT: continue
        th = f"req-{4000 + len(threads)}"
        run(th, {"request": f"Order {qty} {item}s", "team": team,
                 "requester": f"user{team}"})
        threads.append(th)
    rnd.shuffle(threads)                    # order managers answer in
    return threads

def CATALOG_PRICE(item): return po_agent.CATALOG[item][1]

def deploy(mode, budgets=TEAMS, migration=MIG):
    erp, mail, saver = ERP(), Mail(), SqliteSaver()
    threads = paused_runs(saver, erp, mail)
    ledger = Ledger(budgets)                # v2 checks it
    shadow = Ledger(budgets)                # measures over-budget
    v1 = po_agent.build(erp, mail, key_for)
    v2 = build_v2(erp, mail, ledger, key_for)
    vr = VersionedRunner([v1, v2], saver, mode, migration)
    out = {"errors": 0, "issued": 0, "over_budget_issued": 0,
           "held": 0, "first_error": None}
    for th in threads:
        before = len(erp.pos)
        try:
            r = vr.run(th, resume=YES)
            if r["status"] == "interrupted":   # v2 asks again: answer
                r = vr.run(th, resume=YES)
        except Exception as e:
            out["errors"] += 1
            out["first_error"] = out["first_error"] or repr(e)
            continue
        st = r["state"]
        cents = st.get("amount_cents", st.get("amount", 0) * 100)
        if len(erp.pos) > before:
            out["issued"] += 1
            if not shadow.fits(st["team"], cents):
                out["over_budget_issued"] += 1
            shadow.spend(st["team"], cents)
        elif st.get("in_budget") is False:
            out["held"] += 1
    out["asks"] = sum(1 for t, _ in mail.outbox if t == "manager")
    return out

if __name__ == "__main__":
    print("212 paused runs of purchase_order@1; managers answer yes")
    for mode in ("naive", "pin", "migrate"):
        o = deploy(mode)
        print(f"{mode:<8} errors {o['errors']:>3}"
              f"  issued {o['issued']:>3}"
              f"  over budget issued {o['over_budget_issued']:>3}"
              f"  held {o['held']:>3}  manager asks {o['asks']}")
        if o["first_error"]:
            print(f"         first error: {o['first_error']}")
