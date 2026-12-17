# Step 7: Tallis Foods at 1x, 10x and 100x. Labels: [A] assumption, [D] derived, [S] from this scenario's
# runs (out/*.txt), [M] measured here (perf in this file).
import math, time
from invoices import EVAL
from models import MODELS, cost
from score import score
from models import extract

VOLUME = 30_000          # invoices a month [A]
MONTH_END = 0.40         # share that arrives in the last 5 working days [A]
HOURS = 5 * 9            # working hours in those days [A]
REVIEW = 0.036           # share sent to a person in production [S] (incidents.txt: 36 of 1,000)
CLERK_MIN = 3.0          # minutes a clerk spends on one held invoice [A]
CLERK_USD = 32.0         # $ an hour [A]
GPU_RATE = 8 / 0.7 * 3600 * 0.6   # invoices an hour one C GPU serves: 8 at once, 0.7 s, 60% busy [A][D]
B_RPM = 1_000            # provider requests a minute for our tier [A]

per_b = sum(cost("B", d) for d in EVAL) / len(EVAL)          # [S] mean $ an invoice, B
pages = sum(d["pages"] for d in EVAL) / len(EVAL)            # [S]

def row(scale):
    n = VOLUME * scale
    peak_h = n * MONTH_END / HOURS                            # [D]
    b_rpm = peak_h / 60 * 1.06                                # +6% repair and retry calls [S]
    b_usd = n * per_b
    gpus = max(1, math.ceil(peak_h / GPU_RATE))
    c_usd = gpus * MODELS["C"]["fixed"]
    review_h = n * REVIEW * CLERK_MIN / 60
    return n, peak_h, b_rpm, b_usd, gpus, c_usd, review_h

if __name__ == "__main__":
    t0 = time.perf_counter(); k = 0
    for _ in range(5):
        for d in EVAL: score(extract("B", d), d["gold"]); k += 1
    ms = (time.perf_counter() - t0) / k * 1000
    print(f"mock extract + score one invoice: {ms:.3f} ms [M] (the harness itself is never the bottleneck)")
    print(f"mean pages {pages:.2f} [S]; B ${per_b:.5f} an invoice [S]")
    print("scale  invoices/month  peak/hour  B calls/min  B $/month  C GPUs  C $/month  clerk h/month  clerk $/month")
    for s in (1, 10, 100):
        n, p, rpm, bu, g, cu, h = row(s)
        print(f"{s:>4}x  {n:>14,}  {p:9,.0f}  {rpm:11.1f}  {bu:9,.0f}  {g:6d}  {cu:9,.0f}  {h:13,.0f}  {h * CLERK_USD:13,.0f}"
              + ("  B over its request limit" if rpm > B_RPM else ""))
    be = MODELS["C"]["fixed"] / per_b
    print(f"C's one GPU costs the same as B at {be:,.0f} invoices a month ({be / VOLUME:.0f}x today) [D]")
    print("sensitivity at 1x: review share 3.6% -> 7.1% (Dunmore template, debug_cf.txt) adds"
          f" {VOLUME * (0.071 - REVIEW) * CLERK_MIN / 60:.0f} clerk hours a month [D]")
    wrong_cost = 112_028.99 / 1500 * VOLUME
    print(f"first-shipped check: £112,029 underpaid in the simulated month of 1,500 invoices, 5% on the new"
          f" template [S]; at 30,000 invoices that rate is about £{wrong_cost:,.0f} a month [D]")
    print("sensitivity at 1x [D] (one assumption changed at a time):")
    base_h = VOLUME * REVIEW * CLERK_MIN / 60
    rows = [("today", VOLUME * per_b, base_h, VOLUME * MONTH_END / HOURS),
            ("review share 3.6% -> 7.1%", VOLUME * per_b, VOLUME * 0.071 * CLERK_MIN / 60, VOLUME * MONTH_END / HOURS),
            ("B price doubles", 2 * VOLUME * per_b, base_h, VOLUME * MONTH_END / HOURS),
            ("6 min a held invoice, not 3", VOLUME * per_b, base_h * 2, VOLUME * MONTH_END / HOURS),
            ("60% at month end, not 40%", VOLUME * per_b, base_h, VOLUME * 0.60 / HOURS)]
    for name, b, h, pk in rows:
        print(f"   {name:<30} B ${b:6,.0f}/month  clerk {h:5.0f} h = ${h * CLERK_USD:6,.0f}/month  peak {pk:4.0f}/hour")
