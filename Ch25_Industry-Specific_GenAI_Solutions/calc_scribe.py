"""Scenario 02 worked numbers: the audit, what it means at scale, the
return, scaling, sensitivity and how many notes a gate needs. Every
input is an assumption for the case ([A]); outputs are derived ([D])."""
import math

AUDIT_N = 400
FOUND = {"unsupported (any)": 31, "unsupported drug, dose, allergy": 9,
         "high-risk signed unchanged": 3, "important omission": 26,
         "speaker mix-up": 12}
PILOT_VISITS = 2400
CLIN, VISITS_DAY, DAYS = 180, 18, 20          # [A]
LICENCE, CHECK, MIN_VALUE = 300, 40, 2.50     # $ a month, $ a month, $ a min
SAVED_AFTER_FIX = 30                           # min a day [A]
SENT_PER_NOTE = 25                             # [A]
AUDIT_MIN_BEFORE, AUDIT_MIN_AFTER = 9, 2       # min to check one note [A]

def pct(k, n):
    return 100.0 * k / n

print("== Audit of 400 notes")
for k, v in FOUND.items():
    print(f"  {k:34} {v:3}  {pct(v, AUDIT_N):5.2f}%")
r = FOUND["high-risk signed unchanged"] / AUDIT_N
print(f"  pilot notes with a signed high-risk error: {r * PILOT_VISITS:.0f}"
      f" of {PILOT_VISITS:,}")

notes_month = CLIN * VISITS_DAY * DAYS
print("\n== All 180 clinicians, per month")
print(f"  notes {notes_month:,}")
for rate in (0.0075, 0.0025, 0.0010):
    print(f"  at {rate:.2%} signed high-risk: {notes_month * rate:5.0f}")

print("\n== Return")
day = (LICENCE + CHECK) / DAYS
print(f"  cost per clinician-day ${day:.2f}; break-even "
      f"{day / MIN_VALUE:.1f} min a day")
cost = CLIN * (LICENCE + CHECK) * 12
value = SAVED_AFTER_FIX * DAYS * 12 * MIN_VALUE * CLIN
print(f"  annual cost ${cost:,.0f}; time value at {SAVED_AFTER_FIX} min "
      f"${value:,.0f}; ratio {value / cost:.1f}x")

print("\n== How many audited notes prove a rate is below a target?")
print("  (zero errors found; 95% confidence; n = ln 0.05 / ln(1 - p))")
for p in (0.0075, 0.0025, 0.0010):
    n = math.ceil(math.log(0.05) / math.log(1 - p))
    print(f"  below {p:.2%}: {n:,} notes")
print(f"  400 notes with zero errors only show below "
      f"{1 - 0.05 ** (1 / 400):.2%}")

print("\n== Scaling (x = clinicians / 180)")
print(f"  {'':30}{'1x':>10}{'10x':>12}{'100x':>14}")
for name, f in [
    ("notes a day", lambda x: CLIN * x * VISITS_DAY),
    ("sentences checked a day", lambda x: CLIN * x * VISITS_DAY * SENT_PER_NOTE),
    ("check calls a second, peak 3x", lambda x: CLIN * x * VISITS_DAY *
     SENT_PER_NOTE / (10 * 3600) * 3),
    ("audit h a week, 1% sample, before", lambda x: CLIN * x * VISITS_DAY * 5
     * 0.01 * AUDIT_MIN_BEFORE / 60),
    ("audit h a week, 1% sample, spans", lambda x: CLIN * x * VISITS_DAY * 5
     * 0.01 * AUDIT_MIN_AFTER / 60),
    ("cost a year, $", lambda x: CLIN * x * (LICENCE + CHECK) * 12)]:
    print(f"  {name:30}" + "".join(f"{f(x):{w},.1f}" for x, w in
                                   ((1, 10), (10, 12), (100, 14))))

print("\n== Sensitivity: annual net value ($ thousands) by minutes saved")
print(f"  {'licence $/month':16}" + "".join(f"{m:>9} min" for m in
                                         (10, 20, 30, 40)))
for lic in (200, 300, 450):
    row = [(m * DAYS * 12 * MIN_VALUE - (lic + CHECK) * 12) * CLIN / 1000
           for m in (10, 20, 30, 40)]
    print(f"  {lic:<16}" + "".join(f"{v:13,.0f}" for v in row))

print("\n== Alternatives, 180 clinicians, per year")
MED_SHARE, PHARM_MIN, PHARM_RATE = 0.40, 2, 80   # [A] notes with a med change, min each, $/h
pharm = notes_month * MED_SHARE * PHARM_MIN / 60 * PHARM_RATE * 12
print(f"  pharmacist check on every med change: {notes_month * MED_SHARE:,.0f} notes"
      f" a month, ${pharm:,.0f} a year")
for name, mins, cost, rate in [("recommended: fix + gates", 30, cost, 0.0025),
                               ("expand as is", 40, CLIN * LICENCE * 12, 0.0075),
                               ("as is + pharmacist check", 38, CLIN * LICENCE * 12 + pharm,
                                0.0075)]:
    val = mins * DAYS * 12 * MIN_VALUE * CLIN
    print(f"  {name:28} saved {mins} min  value ${val:,.0f}  cost ${cost:,.0f}  "
          f"net ${val - cost:,.0f}  signed high-risk at gate rate {notes_month * 12 * rate:,.0f} a year")

print("\n== Auditor time for a gate audit (2 auditors share it)")
for n in (400, 1197, 2995):
    print(f"  {n:5,} notes: {n * AUDIT_MIN_BEFORE / 60:6.1f} h checking against audio, "
          f"{n * AUDIT_MIN_AFTER / 60:5.1f} h with sentence spans")
print("\n== Vendor model halves unsupported statements, nothing else changes")
print(f"  signed high-risk {0.75 / 2:.3f}%  -> {notes_month * 0.0075 / 2:.0f} a month at 180 clinicians")
