"""Scenario 04 worked numbers: pipeline vs vision model vs a router by page type.

Every input is an assumption for the interview [A]; every output is derived from them [D].
Run: python3 calc_vision.py   (output saved to out/calc_vision.txt)
"""

MIX = {"text": 0.50, "table": 0.30, "drawing": 0.12, "scan": 0.08}          # share of questions [A]
ACC = {"pipeline": {"text": 0.97, "table": 0.93, "drawing": 0.41, "scan": 0.78},   # correct answers [A]
       "vision":   {"text": 0.95, "table": 0.90, "drawing": 0.88, "scan": 0.90}}
COST = {"pipeline": 0.002, "vision": 0.018}       # $ per question [A]
P50 = {"pipeline": 1.2, "vision": 3.8}            # seconds [A]
CONF_WRONG = {"pipeline": 0.10, "vision": 0.45}   # share of misses stated as a number, not a refusal [A]
REGION_CHECK = 0.80                               # share of vision's confident misses the region check turns into refusals [A]
NEEDS_EYES = ("drawing", "scan")
RECALL, FALSE_ROUTE = 0.95, 0.03                  # router: eyes pages caught; text/table pages sent to vision [A]
MONTH = 40_000                                    # questions a month [A]


def path_figs(path, shares):
    acc = sum(shares[t] * ACC[path][t] for t in shares)
    return acc


def router():
    """Return accuracy, vision share, cost per question, mean latency, confident-wrong rate."""
    acc = vis = cw = 0.0
    for t, m in MIX.items():
        to_vis = RECALL if t in NEEDS_EYES else FALSE_ROUTE
        for path, share in (("vision", to_vis), ("pipeline", 1 - to_vis)):
            w = m * share
            a = ACC[path][t]
            acc += w * a
            miss_conf = (1 - a) * CONF_WRONG[path]
            if path == "vision":
                miss_conf *= (1 - REGION_CHECK)
                vis += w
            cw += w * miss_conf
    cost = vis * COST["vision"] + (1 - vis) * COST["pipeline"]
    lat = vis * P50["vision"] + (1 - vis) * P50["pipeline"]
    return acc, vis, cost, lat, cw


def single(path, check=False):
    acc = path_figs(path, MIX)
    cw = sum(MIX[t] * (1 - ACC[path][t]) * CONF_WRONG[path] for t in MIX)
    if check and path == "vision":
        cw *= (1 - REGION_CHECK)
    return acc, COST[path], P50[path], cw


def main():
    print("== accuracy by path (weighted by question mix) [D]")
    for path in ("pipeline", "vision"):
        terms = " + ".join(f"{MIX[t]:.2f}x{ACC[path][t]:.0%}" for t in MIX)
        print(f"{path:9s} {terms} = {path_figs(path, MIX):.1%}")
    ideal = sum(MIX[t] * ACC["vision" if t in NEEDS_EYES else "pipeline"][t] for t in MIX)
    print(f"router, perfect routing = {ideal:.1%}")

    print("\n== three designs at 40,000 questions a month [D]")
    print(f"{'design':26s} {'accuracy':>8s} {'$/q':>8s} {'$/month':>9s} {'mean s':>7s} {'conf wrong/10k':>15s}")
    rows = [("pipeline only", *single("pipeline")),
            ("vision only, no check", *single("vision")),
            ("vision only, region check", *single("vision", True))]
    acc, vis, cost, lat, cw = router()
    rows.append(("router + region check", acc, cost, lat, cw))
    for name, a, c, l, w in rows:
        print(f"{name:26s} {a:8.1%} {c:8.4f} {c*MONTH:9,.0f} {l:7.2f} {w*10_000:15.0f}")
    print(f"router sends {vis:.1%} of questions to the vision model "
          f"(recall {RECALL:.0%} on drawings and scans, {FALSE_ROUTE:.0%} of text and tables by mistake)")

    print("\n== scaling the router [D]")
    print(f"{'':12s} {'questions/month':>16s} {'vision calls/day':>17s} {'peak vision/min':>16s} {'$/month':>10s}")
    for k in (1, 10, 100):
        q = MONTH * k
        per_day = q / 30 * vis
        peak = per_day * 0.15 / 60          # 15% of a day's traffic in the busiest hour [A]
        print(f"{str(k)+'x':12s} {q:16,} {per_day:17,.0f} {peak:16,.1f} {q*cost:10,.0f}")

    print("\n== sensitivity: router $ per question [D]")
    shares = (0.10, 0.20, 0.40)
    print("vision price  " + "  ".join(f"share {s:.0%}" for s in shares))
    for f in (0.25, 0.5, 1.0, 2.0):
        vals = [s * COST["vision"] * f + (1 - s) * COST["pipeline"] for s in shares]
        print(f"x{f:<4} ${COST['vision']*f:.4f}  " + "    ".join(f"${v:.4f}" for v in vals))
    print("\n== break-even: vision price at which vision-only costs the same as the router today")
    print(f"vision-only would need ${cost:.4f} a question, {cost/COST['vision']:.0%} of today's price")


if __name__ == "__main__":
    main()
