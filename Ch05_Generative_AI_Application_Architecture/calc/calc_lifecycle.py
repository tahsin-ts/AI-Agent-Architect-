"""Scenario 06 worked numbers: cost and time of the release checks, blast radius
of a bad change by release style, deprecation plan, scaling and sensitivity.

Inputs are assumptions for the interview [A]; results are derived [D].
Run: python3 calc_lifecycle.py
"""
DOCS = 20_000                   # fare-rule documents a day [A]
T_IN, T_OUT = 5_000, 400        # tokens per document [A]
P_IN, P_OUT = 0.80, 3.20        # mid tier, $ per 1M [A]
GOLD = 600                      # labelled documents [A]
PAR, CALL_S = 20, 10            # parallel eval calls, seconds per call [A]
BAD = 0.18                      # documents the Friday edit broke [A]
FRIDAY_H = 64                   # Friday 16:40 to Monday 08:40 [A]
INVOICE_PER_DOC = 1_240 / (DOCS / 24 * FRIDAY_H * BAD)   # calibrated to the incident


def doc_cost():
    return (T_IN * P_IN + T_OUT * P_OUT) / 1e6


def bad_docs(share, minutes):
    return DOCS / 1440 * minutes * share * BAD


def main():
    c = doc_cost()
    print("1. Cost and time of the checks [D]")
    print(f"   per document          ${c:.4f}")
    print(f"   offline eval per PR   {GOLD} x 2 versions = ${GOLD * 2 * c:.2f},"
          f" {GOLD * 2 / PAR * CALL_S / 60:.0f} minutes at {PAR} parallel")
    print(f"   shadow per release    2 days x {DOCS:,} = ${2 * DOCS * c:,.0f}")
    print(f"   production per day    ${DOCS * c:,.0f}")
    print(f"   one release in total  ${GOLD * 2 * c + 2 * DOCS * c:,.0f}")
    print()
    print("2. Blast radius of the Friday edit [D]")
    print("   release style                      share  found after   bad docs  invoices")
    rows = [("edit in place, found Monday", 1.00, FRIDAY_H * 60),
            ("edit in place, zero-fee alert", 1.00, 15),
            ("canary 5%, auto rollback", 0.05, 5),
            ("offline gate (blocked)", 0.00, 0)]
    for name, share, mins in rows:
        b = bad_docs(share, mins)
        print(f"   {name:<34} {share:>5.0%} {mins:>8,} min {b:>9,.1f} {b * INVOICE_PER_DOC:>9,.1f}")
    print()
    print("3. Model deprecation plan, 90 days [D]")
    plan = [("owner reads notice, picks candidates", 5), ("offline eval of 2 candidates", 5),
            ("prompt changes for the winner", 20), ("re-run gates", 5),
            ("shadow", 2), ("canary 5/25/100", 3), ("buffer for one failed canary", 35)]
    day = 0
    for step, d in plan:
        day += d
        print(f"   day {day - d:>2}-{day:<2} {step}")
    print(f"   live on the new model by day {day - 35}; with one failed canary by day {day};"
          f" {90 - day} days spare")
    print()
    print("4. Scaling [D]")
    print("   x     docs/day   prod $/day  shadow $/release  airlines  gold docs (15/airline)")
    for x, airlines in ((1, 40), (10, 120), (100, 300)):
        print(f"   {x:<4} {DOCS * x:>10,} {DOCS * x * c:>11,.0f} {2 * DOCS * x * c:>17,.0f}"
              f" {airlines:>9} {airlines * 15:>10,}")
    print()
    print("5. Sensitivity: bad documents before rollback [D]")
    print("   detect in   canary 1%   canary 5%   canary 25%   all traffic")
    for m in (2, 5, 15, 60):
        row = [bad_docs(s, m) for s in (0.01, 0.05, 0.25, 1.0)]
        print(f"   {m:>5} min " + "".join(f"{v:>12.1f}" for v in row))
    print()
    print("6. Where prompts live: time to undo a bad version at 100% traffic [D]")
    print("   design                                 detect     undo     total  bad docs")
    for name, undo in (("prompt in code, revert + CI + deploy", 25.0),
                       ("registry bundle, move the alias", 0.5)):
        total = 5 + undo
        print(f"   {name:<38} 5 min {undo:>5} min {total:>5} min {bad_docs(1.0, total):>8.1f}")


if __name__ == "__main__":
    main()
