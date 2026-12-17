"""Scenario 01 worked numbers: Harbourline Mutual, twelve AI ideas, one quarter.

Every input is an assumption for the interview [A]; every printed result is derived from them [D].
Run: python3 calc_ideas.py   (output saved to out/calc_ideas.txt)
"""
import math

GBP_USD = 1.27            # [A] dollars per pound
WAGE = 38                 # [A] loaded cost of a claims handler, pounds an hour
DAYS = 220                # [A] working days a year
REAL = 0.40               # [A] share of saved minutes that becomes value

# no, idea, kind (R rules/search, M classic ML, G generative AI, N not now), value 1-5, feasibility now 1-5 [A]
IDEAS = [(1, "Route claim emails", "M", 3.2, 4.4), (2, "Draft email replies", "G", 4.0, 3.9),
         (3, "Motor fraud score", "M", 4.6, 2.4), (4, "Coverage chatbot", "G", 3.8, 1.8),
         (5, "Pay small claims fast", "R", 3.4, 4.8), (6, "Summarise claim files", "G", 4.5, 4.1),
         (7, "Find similar claims", "R", 2.6, 4.2), (8, "Renewal churn model", "M", 3.0, 3.3),
         (9, "Read repair estimates", "G", 3.6, 3.4), (10, "AI sets premiums", "N", 4.2, 1.0),
         (11, "Translate letters", "G", 2.0, 4.6), (12, "Photo damage severity", "N", 3.9, 1.5)]


def tok_cost(n, tin, tout, pin=3.0, pout=15.0):
    """Model cost in dollars for n calls of tin input and tout output tokens, prices per million [A]."""
    return n * (tin * pin + tout * pout) / 1e6


def main():
    print("== 1. Twelve ideas: value x feasibility (both 1-5, assumed) [A], rank [D]")
    rows = sorted(IDEAS, key=lambda r: -(r[3] * r[4]))
    for i, (no, name, kind, v, f) in enumerate(rows):
        quad = ("start" if i < 3 else "next quarter" if v >= 3.3 and f >= 3.3
                else "later, named blocker" if kind != "N" else "not now")
        print(f"  {no:2d} {name:24s} {kind}  value {v:.1f}  feas {f:.1f}  product {v*f:5.2f}  {quad}")

    print("\n== 2. Value of the three picks [D]")
    h6 = 140 * 6 * 10 / 60
    v6 = h6 * REAL * DAYS * WAGE
    h2 = 2000 * 3 / 60
    v2 = h2 * REAL * DAYS * WAGE
    h5 = 120 * 25 * 0.70 / 60          # 120 small claims a day, 25 handler min each, 70% paid by rules [A]
    v5 = h5 * REAL * DAYS * WAGE
    for n, h, v in (("idea 6 summaries", h6, v6), ("idea 2 drafts", h2, v2), ("idea 5 rules", h5, v5)):
        print(f"  {n:18s} saved {h:6.1f} h a day; counted at {REAL:.0%}: {h*REAL:5.1f} h a day; "
              f"£{v:,.0f} a year")
    total_v = v6 + v2 + v5
    print(f"  total value £{total_v:,.0f} a year")

    print("\n== 3. Model and people cost [D]")
    n6, n2 = 140 * 6 * DAYS, 2000 * DAYS
    c6, c2 = tok_cost(n6, 12000, 800), tok_cost(n2, 3000, 400)
    print(f"  idea 6: {n6:,} files x (12,000 in, 800 out) = ${c6:,.0f} a year (${c6/n6:.3f} a file)")
    print(f"  idea 2: {n2:,} emails x (3,000 in, 400 out) = ${c2:,.0f} a year (${c2/n2:.3f} an email)")
    model_gbp = (c6 + c2) / GBP_USD
    people = 95_000 + 25_000            # one engineer, part of a senior handler for reviews [A]
    print(f"  model £{model_gbp:,.0f}; people £{people:,}; total cost £{model_gbp + people:,.0f}")
    print(f"  value / model cost = {total_v / model_gbp:.0f}x; value / all cost = {total_v/(model_gbp+people):.1f}x")
    print(f"  payback: {(model_gbp + people) / (total_v / 12):.1f} months of full value")

    print("\n== 4. How many checked summaries prove a missed-exclusion rate (zero misses, 95%) [D]")
    for target in (0.05, 0.02, 0.01):
        n = math.ceil(math.log(0.05) / math.log(1 - target))
        print(f"  to show the rate is below {target:.0%}: {n} summaries with no miss")
    for n in (50, 300):
        print(f"  {n} checked, no miss: 95% upper bound {1 - 0.05 ** (1 / n):.1%}")

    print("\n== 5. Scaling the shared service: 1x, 10x, 100x handlers [D]")
    print(f"  {'':34s}{'1x':>12s}{'10x':>12s}{'100x':>12s}")
    for lab, f in [("handlers", lambda k: 140 * k),
                   ("summaries a day", lambda k: 840 * k),
                   ("drafts a day", lambda k: 2000 * k),
                   ("tokens a day (millions)", lambda k: (840 * 12800 + 2000 * 3400) * k / 1e6),
                   ("calls a minute, busiest hour (15%)", lambda k: (840 + 2000) * k * 0.15 / 60),
                   ("model $ a month (22 days)", lambda k: (tok_cost(840, 12000, 800) + tok_cost(2000, 3000, 400)) * 22 * k)]:
        vals = [f(k) for k in (1, 10, 100)]
        fmt = (lambda x: f"{x:,.1f}") if "minute" in lab or "millions" in lab else (lambda x: f"{x:,.0f}")
        print(f"  {lab:34s}" + "".join(f"{fmt(x):>12s}" for x in vals))

    print("\n== 6. Sensitivity: idea 6 value a year, minutes saved per file x share counted [D]")
    print("  " + "minutes".ljust(10) + "".join(f"{r:>12.0%}" for r in (0.2, 0.4, 0.6)))
    for m in (5, 10, 15):
        print(f"  {m:<10d}" + "".join(f"{'£' + format(round(140*6*m/60*r*DAYS*WAGE), ','):>12s}" for r in (0.2, 0.4, 0.6)))
    be = (c6 / GBP_USD + 60_000) / (140 * 6 / 60 * REAL * DAYS * WAGE)
    print(f"  idea 6 pays its model cost plus half the people cost at {be:.2f} min saved per file")


if __name__ == "__main__":
    main()
