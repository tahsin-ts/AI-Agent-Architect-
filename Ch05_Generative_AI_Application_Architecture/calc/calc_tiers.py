"""Scenario 03 worked numbers: cost and quality of four multi-model options,
scaling, and sensitivity to the check's catch rate and the small model's price.

All inputs are assumptions for the interview [A]; results are derived [D].
Run: python3 calc_tiers.py
"""
CALLS = 12_000_000                      # model calls a month [A]
MIX = {"support_chat": 0.40, "email_triage": 0.30,
       "trip_planner": 0.16, "review_summary": 0.14}
TOKENS = {"support_chat": (2500, 250), "email_triage": (800, 40),
          "trip_planner": (3000, 900), "review_summary": (4000, 200)}
PRICE = {"small": (0.15, 0.60), "mid": (0.80, 3.20), "frontier": (2.50, 10.00)}
LAT = {"small": 0.9, "mid": 1.8, "frontier": 3.2}   # seconds per call [A]
PASS = {"support_chat": {"small": 0.78, "mid": 0.89, "frontier": 0.92},
        "email_triage": {"small": 0.94, "mid": 0.96, "frontier": 0.97},
        "trip_planner": {"small": 0.60, "mid": 0.80, "frontier": 0.90},
        "review_summary": {"small": 0.91, "mid": 0.94, "frontier": 0.95}}
EASY_SMALL = 0.90    # small model on the easy 55% of support questions [A]
CHECK_COST = 0.00003  # schema check + confidence read, $ per call [A]

PLANS = {
    "A  one frontier model": {f: [(1.0, "frontier", None)] for f in MIX},
    "A+ frontier + check, retry": {f: [(1.0, "frontier", "frontier")] for f in MIX},
    "B  one model per feature": {
        "support_chat": [(1.0, "mid", None)], "email_triage": [(1.0, "small", None)],
        "trip_planner": [(1.0, "frontier", None)],
        "review_summary": [(1.0, "small", None)]},
    "C  tiers + check": {
        "support_chat": [(0.55, "small", "mid"), (0.45, "mid", "frontier")],
        "email_triage": [(1.0, "small", "mid")],
        "trip_planner": [(1.0, "frontier", "frontier")],
        "review_summary": [(1.0, "small", "mid")]},
}


def cost(f, tier, scale=1.0):
    i, o = TOKENS[f]
    pi, po = PRICE[tier]
    k = scale if tier == "small" else 1.0
    return (i * pi + o * po) * k / 1e6


def evaluate(plan, catch=0.60, false_alarm=0.02, small_price=1.0):
    total = quality = latency = escalated = 0.0
    per = {}
    for f, parts in plan.items():
        fc = fq = fe = fl = 0.0
        for share, tier, up in parts:
            p = EASY_SMALL if (f == "support_chat" and tier == "small") else PASS[f][tier]
            esc = catch * (1 - p) + false_alarm if up else 0.0
            q = p + catch * (1 - p) * PASS[f][up] if up else p
            c = cost(f, tier, small_price) + (CHECK_COST if up else 0)
            c += esc * cost(f, up, small_price) if up else 0
            fc += share * c
            fq += share * q
            fe += share * esc
            fl += share * (LAT[tier] + (esc * LAT[up] if up else 0))
        per[f] = (fc, fq, fe)
        total += MIX[f] * fc
        quality += MIX[f] * fq
        escalated += MIX[f] * fe
        latency += MIX[f] * fl
    return total, quality, escalated, latency, per


def main():
    print("1. Cost per call by tier ($) [D]")
    for f in MIX:
        print(f"   {f:15}" + "".join(f"  {t} {cost(f, t):.5f}" for t in PRICE))
    print()
    print("2. Options at 12M calls a month [D]")
    print(f"   {'option':28}{'$/call':>9}{'$/month':>10}{'quality':>9}"
          f"{'escal.':>8}{'avg s':>7}")
    res = {}
    for name, plan in PLANS.items():
        c, q, e, lat, per = evaluate(plan)
        res[name[:2].strip()] = (c, q)
        print(f"   {name:28}{c:9.5f}{c * CALLS:10,.0f}{q:9.1%}{e:8.1%}{lat:7.2f}")
    print()
    print("   C per feature:")
    for f, (fc, fq, fe) in evaluate(PLANS["C  tiers + check"])[4].items():
        print(f"     {f:15} $/call {fc:.5f}  pass {fq:.1%}  escalated {fe:.1%}")
    print()
    print("3. Scaling: $ a month [D]")
    print("   calls/month      A          B          C        C saves vs A")
    for x in (1, 3, 10):
        a, b, c = (res[k][0] * CALLS * x for k in ("A", "B", "C"))
        print(f"   {CALLS * x / 1e6:>5.0f}M   {a:>10,.0f} {b:>10,.0f} {c:>10,.0f} {a - c:>12,.0f}")
    print()
    print("4. Sensitivity of C to the check's catch rate [D]")
    print("   catch   $/month   quality   vs B quality")
    qb = res["B"][1]
    for k in (0.22, 0.40, 0.60, 0.75):
        c, q, *_ = evaluate(PLANS["C  tiers + check"], catch=k)
        print(f"   {k:>5.0%} {c * CALLS:>9,.0f} {q:>9.1%} {q - qb:>+10.1%}")
    print()
    print("5. Sensitivity of C to the small model's price [D]")
    for s in (0.5, 1.0, 2.0, 4.0):
        c, q, *_ = evaluate(PLANS["C  tiers + check"], small_price=s)
        print(f"   small price x{s:<4} $/month {c * CALLS:>8,.0f}  quality {q:.1%}")


if __name__ == "__main__":
    main()
