"""Scenario 06 worked numbers: Cobalt Energy, an email-drafting pilot taken to 220 agents.

Every input is an assumption for the interview [A]; results are derived [D].
Run: python3 calc_pilot.py   (output saved to out/calc_pilot.txt)
"""
import math

AGENTS, EMAILS, DAYS, WAGE = 220, 9000, 250, 24        # [A] agents, emails a day, working days, £ an hour
GBP_USD = 1.27
PRICE = 0.01                                            # [A] dollars a draft
TEAM = 180_000                                          # [A] two platform engineers, part of an owner, reviews
SIMPLE_ALL, SIMPLE_PILOT = 0.45, 0.80                   # [A] share of simple emails, all queues vs pilot queues
SAVE_SIMPLE, SAVE_COMPLEX = 2.35, 1.20                  # [A] minutes saved per email by type


def value(minutes, share=0.5):
    return EMAILS * minutes / 60 * share * WAGE * DAYS


def main():
    print("== 1. The pilot's number and what all queues should expect [D]")
    pilot = SIMPLE_PILOT * SAVE_SIMPLE + (1 - SIMPLE_PILOT) * SAVE_COMPLEX
    allq = SIMPLE_ALL * SAVE_SIMPLE + (1 - SIMPLE_ALL) * SAVE_COMPLEX
    print(f"  pilot queues: {SIMPLE_PILOT:.0%} simple -> {pilot:.2f} min saved (measured 7.5 -> 5.4 = 2.1)")
    print(f"  all queues:   {SIMPLE_ALL:.0%} simple -> {allq:.2f} min saved ({allq/2.1:.0%} of the pilot)")

    print("\n== 2. Value and cost a year [D]")
    for lab, m in (("pilot saving 2.1 min", 2.1), ("mix-adjusted 1.72 min", round(allq, 2))):
        h = EMAILS * m / 60
        print(f"  {lab:22s}: {h:5.0f} h a day; counted at 50%: £{value(m):,.0f} a year")
    model = EMAILS * DAYS * PRICE
    print(f"  model: {EMAILS:,} x {DAYS} x ${PRICE} = ${model:,.0f} a year (£{model/GBP_USD:,.0f})")
    print(f"  team: £{TEAM:,}; total cost £{TEAM + model/GBP_USD:,.0f}")
    print(f"  value / cost: {value(2.1)/(TEAM+model/GBP_USD):.1f}x at 2.1 min; "
          f"{value(allq)/(TEAM+model/GBP_USD):.1f}x mix-adjusted")
    be = (TEAM + model / GBP_USD) / (EMAILS / 60 * 0.5 * WAGE * DAYS)
    print(f"  break-even: {be:.2f} min saved per email at 50% counted")

    print("\n== 3. Gates you can prove [D]")
    for target in (0.02, 0.01):
        print(f"  wrong-fact rate below {target:.0%}: {math.ceil(math.log(0.05)/math.log(1-target))} drafts checked, none wrong")
    sd, diff = 3.0, 0.5                                # [A] handle time spread, difference to detect
    n = 2 * (1.96 + 0.84) ** 2 * sd ** 2 / diff ** 2
    print(f"  emails per arm to see a {diff} min handle-time change (sd {sd} min): {math.ceil(n):,}")
    for stage, share in (("10%", 0.10), ("50%", 0.50), ("100%", 1.0)):
        a = round(AGENTS * share)
        print(f"  stage {stage:4s}: {a:3d} agents, {EMAILS*share:,.0f} emails a day; "
              f"days to {math.ceil(n):,} drafted emails: {math.ceil(n/(EMAILS*share)):d}")

    print("\n== 4. Scaling: 1x, 10x, 100x agents [D]")
    print(f"  {'':34s}{'1x':>12s}{'10x':>12s}{'100x':>12s}")
    for lab, f, fmt in [("agents", lambda k: AGENTS * k, "{:,.0f}"),
                        ("drafts a day", lambda k: EMAILS * k, "{:,.0f}"),
                        ("calls a minute, busiest hour (14%)", lambda k: EMAILS * k * 0.14 / 60, "{:,.1f}"),
                        ("model $ a month (21 days)", lambda k: EMAILS * k * 21 * PRICE, "${:,.0f}"),
                        ("knowledge lookups a minute, peak", lambda k: EMAILS * k * 0.14 / 60 * 3, "{:,.0f}")]:
        print(f"  {lab:34s}" + "".join(f"{fmt.format(f(k)):>12s}" for k in (1, 10, 100)))

    print("\n== 5. Sensitivity: value a year, minutes saved x share counted [D]")
    print("  " + "minutes".ljust(10) + "".join(f"{r:>12.0%}" for r in (0.3, 0.5, 0.7)))
    for m in (1.0, round(allq, 2), 2.1):
        print(f"  {m:<10}" + "".join(f"{'£' + format(round(value(m, r)), ','):>12s}" for r in (0.3, 0.5, 0.7)))


if __name__ == "__main__":
    main()
