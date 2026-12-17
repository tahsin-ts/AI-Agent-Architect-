"""Scenario 03 worked numbers: the claim audit, client exposure, the
return, how big a gate audit must be, scaling and sensitivity.
Inputs are assumptions for the case [A]; outputs are derived [D]."""
import math

CLAIMS, WRONG, ANSWERS, BAD_ANSWERS = 1640, 71, 500, 58
TYPES = {"scale or unit": 22, "period mismatch": 19, "arithmetic": 13,
         "wrong entity": 10, "stale source": 7}
ADVISORS, Q_DAY, DAYS = 1200, 6000, 21
CLIENT_SHARE = 0.05             # answers that end up in client text [A]
REVIEW_MIN = 4                  # compliance minutes per client draft [A]
COST_M, MINUTE, SAVED = 90, 2.0, 18

print("== Audit")
print(f"  wrong claims {WRONG}/{CLAIMS} = {100 * WRONG / CLAIMS:.1f}%;"
      f" answers with one or more {BAD_ANSWERS}/{ANSWERS} = {100 * BAD_ANSWERS / ANSWERS:.1f}%;"
      f" claims per answer {CLAIMS / ANSWERS:.2f}")
for k, v in TYPES.items():
    print(f"  {k:16} {v:3}  {100 * v / WRONG:5.1f}%")
unit_period = TYPES["scale or unit"] + TYPES["period mismatch"]
print(f"  unit or period: {unit_period} = {100 * unit_period / WRONG:.1f}%")

print("\n== Exposure per day")
client = Q_DAY * CLIENT_SHARE
print(f"  answers a day {Q_DAY:,}; with a wrong number {Q_DAY * BAD_ANSWERS / ANSWERS:,.0f}")
print(f"  client-bound answers {client:.0f}; with a wrong number {client * BAD_ANSWERS / ANSWERS:.0f}")
print(f"  compliance review {client * REVIEW_MIN / 60:.0f} h a day")

print("\n== Return")
day = COST_M / DAYS
print(f"  cost per advisor-day ${day:.2f}; break-even {day / MINUTE:.1f} min")
cost = ADVISORS * COST_M * 12
for m in (18, 12, 8):
    v = m * DAYS * 12 * MINUTE * ADVISORS
    print(f"  {m:2} min saved: value ${v:,.0f}  cost ${cost:,.0f}  net ${v - cost:,.0f}")

print("\n== Claims a gate audit needs (zero wrong found, 95%)")
for p in (0.005, 0.002, 0.001):
    n = math.ceil(math.log(0.05) / math.log(1 - p))
    print(f"  below {p:.1%}: {n:,} claims = {n / (CLAIMS / ANSWERS):,.0f} answers")

print("\n== Scaling (x = questions / 6,000)")
rows = [("questions a day", lambda x: Q_DAY * x),
        ("numeric claims checked a day", lambda x: Q_DAY * x * CLAIMS / ANSWERS),
        ("tool calls a second, peak 4x", lambda x: Q_DAY * x * (CLAIMS / ANSWERS + 1.5) / (8 * 3600) * 4),
        ("client drafts to review a day", lambda x: Q_DAY * x * CLIENT_SHARE),
        ("review hours a day", lambda x: Q_DAY * x * CLIENT_SHARE * REVIEW_MIN / 60),
        ("reviewers needed (6 h a day)", lambda x: Q_DAY * x * CLIENT_SHARE * REVIEW_MIN / 60 / 6)]
for name, f in rows:
    print(f"  {name:32}" + "".join(f"{f(x):12,.1f}" for x in (1, 10, 100)))

print("\n== Sensitivity: client messages with a wrong number, per month")
print(f"  {'client share':14}" + "".join(f"{r:>10.1%}" for r in (0.043, 0.005, 0.001)))
for share in (0.02, 0.05, 0.10):
    msgs = Q_DAY * DAYS * share
    print(f"  {share:<14.0%}" + "".join(f"{msgs * (1 - (1 - r) ** (CLAIMS / ANSWERS)):10,.0f}"
                                       for r in (0.043, 0.005, 0.001)))
