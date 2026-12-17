# Scenario 01, Step 4.5 debugging exercise: the RAG bot quotes the wrong baggage rule for future trips.
# Simulated rules table and 2,000 questions; model calls are mocked (the bot quotes the retrieved rule).
# Run: python3 debug_rules.py
import random
from datetime import date, timedelta
random.seed(4)
TODAY = date(2026, 12, 15)
RULES = []   # (rule_id, topic, version, effective_from, effective_to)
for t in range(1800):
    start = TODAY - timedelta(days=random.randint(200, 900))
    RULES.append((f"R{t:04d}-1", t, 1, start, None))
for t in random.sample(range(1800), 520):            # a share of rules change: some already, some booked to change
    change = TODAY + timedelta(days=random.randint(-120, 120))
    i = next(k for k, r in enumerate(RULES) if r[1] == t and r[4] is None)
    rid, tp, v, s, _ = RULES[i]
    RULES[i] = (rid, tp, v, s, change - timedelta(days=1))
    RULES.append((f"R{t:04d}-2", t, 2, change, None))

def lookup_buggy(topic, travel):
    rows = [r for r in RULES if r[1] == topic and r[3] <= TODAY]           # bug: today, and no effective_to check
    return max(rows, key=lambda r: r[2])

def lookup_fixed(topic, travel):
    rows = [r for r in RULES if r[1] == topic and r[3] <= travel and (r[4] is None or travel <= r[4])]
    return rows[0]

def truth(topic, travel):
    return lookup_fixed(topic, travel)

qs = []
for _ in range(2000):
    gap = random.choice([0] * 5 + [7, 14, 30, 60, 90, 150, 200])               # booking-to-travel days [A]
    qs.append((random.randrange(1800), TODAY + timedelta(days=gap), gap))
print("LOG SAMPLE (buggy retrieval)")
shown = 0
for topic, travel, gap in qs:
    got, want = lookup_buggy(topic, travel), truth(topic, travel)
    if got != want and shown < 4:
        print(f"  q topic=R{topic:04d} travel={travel} retrieved={got[0]} from={got[3]} | rule in force={want[0]} from={want[3]}")
        shown += 1
print("\nWRONG-RULE RATE BY BOOKING-TO-TRAVEL GAP")
print("  gap days   questions   buggy wrong   fixed wrong")
by = {}
for topic, travel, gap in qs:
    b = lookup_buggy(topic, travel) != truth(topic, travel)
    f = lookup_fixed(topic, travel) != truth(topic, travel)
    n, bb, ff = by.get(gap, (0, 0, 0))
    by[gap] = (n + 1, bb + b, ff + f)
tb = tf = 0
for g in sorted(by):
    n, bb, ff = by[g]; tb += bb; tf += ff
    print(f"  {g:>8} {n:>11} {bb:>8} ({bb / n:5.1%}) {ff:>8}")
print(f"  all      {len(qs):>11} {tb:>8} ({tb / len(qs):5.1%}) {tf:>8}")
same_day = [q for q in qs if q[2] == 0]
print(f"\nThe eval set asked only same-day questions: buggy wrong {sum(lookup_buggy(t, d) != truth(t, d) for t, d, _ in same_day)} of {len(same_day)}")
print("Fix: filter effective_from <= travel_date AND (effective_to IS NULL OR travel_date <= effective_to);"
      " eval set gains future-dated questions.")
