# Step 7: the pilot fortnight replayed through four designs, and the
# result in money paid twice and finance-team hours. [S]
from alt_events import Events
from evaluate import score
from prod import Prod
from service import Service, lost_replies, pilot_log
from sync_plan import SyncPlan

BY_HAND, CHECK = 6.0, 0.5          # minutes per invoice [A]
DUP_FIX, LOST_FIX, LATE_FIX = 45.0, 8.0, 20.0   # minutes each [A]
WEEKS = 2


def value(d, r, log):
    """Hours saved a week, and money that left twice."""
    dup = d.payments.duplicates()
    amount = {c["body"]["invoice"]: c["body"]["amount"] for c in log}
    twice = sum(amount[i] * (k - 1) for i, k in dup.items())
    mins = len(log) * (BY_HAND - CHECK) - r["dup"] * DUP_FIX \
        - r["lost"] * (LOST_FIX + BY_HAND) - r["stuck"] * LATE_FIX
    return twice, mins / 60 / WEEKS


if __name__ == "__main__":
    log = pilot_log()
    print(f"pilot replay: {len(log)} invoices, 30 accounts, "
          f"{WEEKS} weeks")
    print(f"{'design':26}{'right':>7}{'twice':>7}{'£ twice':>10}"
          f"{'lost':>6}{'stuck':>6}{'bad ap':>7}{'h/wk':>7}")
    for D in (SyncPlan, Service, Events, Prod):
        d = D(lost_replies(log))
        r = score(d, log)
        twice, hours = value(d, r, log)
        print(f"{d.name:26}{r['right']:>7.1%}{r['dup']:>7}"
              f"{twice:>10,.0f}{r['lost']:>6}{r['stuck']:>6}"
              f"{r['bad_appr']:>7}{hours:>7.0f}")
