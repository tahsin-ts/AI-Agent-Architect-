# Step 5.7: keys (5.2) against lookup-first (lookup.py) in three
# conditions, 200 requests each, real counts printed below.
import random
from effects import ERP
from lookup import LaggyERP, issue_po_lookup

S = {"vendor": "Fabrikam", "amount": 15800}

def run(design, lag, crash_p, dup_p, retry_s=30, n=200, seed=5):
    rnd = random.Random(seed)
    keyed, laggy = ERP(), LaggyERP(lag)
    jobs = []                       # (start time, thread)
    for i in range(n):
        t, th = i * 60.0, f"req-{3000 + i}"
        jobs.append((t, th))
        if rnd.random() < crash_p:  # died after create, before save
            jobs.append((t + retry_s, th))
        if rnd.random() < dup_p:    # queue hands it to a 2nd worker
            jobs.append((t + 0.2, th))
    for t, th in sorted(jobs):
        if design == "keys":
            keyed.create_po(S["vendor"], "server", 2, S["amount"],
                            key=f"{th}:po")
        else:
            issue_po_lookup(laggy, th, S, t)
    erp = keyed if design == "keys" else laggy
    return len(erp.pos) - n, erp.calls

if __name__ == "__main__":
    cases = [("crash, retry after 30 s, index lag 1 s", 1, .3, 0),
             ("crash, retry after 30 s, index lag 60 s", 60, .3, 0),
             ("queue delivers twice, 0.2 s apart", 1, 0, .05)]
    print(f"{'condition':42}{'keys extra/calls':>18}"
          f"{'lookup extra/calls':>20}")
    for name, lag, c, d in cases:
        ke, kc = run("keys", lag, c, d)
        le, lc = run("lookup", lag, c, d)
        print(f"{name:42}{ke:>9} / {kc:<6}{le:>11} / {lc:<6}")
