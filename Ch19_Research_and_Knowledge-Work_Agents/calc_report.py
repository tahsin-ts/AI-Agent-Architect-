"""Scenario 03 worked numbers for Atlas. [A] assumed, [D] derived by
the formula shown, [S] seeded simulation of 2,000 reports."""
import math, random

FACTS = 25          # [A] key figures per report
MENTIONS = 2.2      # [A] times each figure is written, on average
STALE = 0.055       # [A] figures with a conflicting passage in context
PICK = 0.20         # [A] a free-text mention uses the stale value
OUT_NEED, OUT_SD, LIMIT = 13_600, 1_200, 16_000   # [A] tokens
PREAMBLE = 600      # [A] tokens the model writes before section 1
TOK_S = 26          # [A] output tokens per second, large model
IN_USD, OUT_USD = 3e-6, 15e-6   # [A] large model $ per token
SMALL = 0.1         # [A] small model costs 10% of the large one

def contradiction_rate(stale, pick, rng, n=2000, by_id=False):
    bad = 0
    for _ in range(n):
        hit = False
        for _ in range(FACTS):
            m = 1 + int(rng.random() < MENTIONS - 1) + \
                int(rng.random() < 0.2)          # 1-3 mentions
            if by_id or rng.random() >= stale:
                continue
            vals = {rng.random() < pick for _ in range(m)}
            if len(vals) > 1:                    # two values written
                hit = True
        bad += hit
    return 100 * bad / n

rng = random.Random(195)
print(f"reports with a contradicting figure [S]: one call "
      f"{contradiction_rate(STALE, PICK, rng):.1f}%, figures by id "
      f"{contradiction_rate(STALE, PICK, rng, by_id=True):.1f}%")
z = (LIMIT - OUT_NEED - PREAMBLE) / OUT_SD
trunc = 0.5 * math.erfc(z / math.sqrt(2))
print(f"truncated one-call reports [D]: P(output > {LIMIT:,}) = "
      f"{100 * trunc:.1f}%")
one_call = (OUT_NEED + PREAMBLE) / TOK_S
print(f"one call writing time [D]: {OUT_NEED + PREAMBLE:,} / {TOK_S}"
      f" = {one_call / 60:.1f} min")
stages = [("outline", 20), ("packs", 2), ("8 sections, parallel",
          1_800 / TOK_S), ("checker + 20% retried once",
          15 + 0.2 * (1_800 / TOK_S + 15)), ("summary + editor pass",
          (350 + 1_000) / TOK_S)]
tot = sum(s for _, s in stages)
for name, s in stages:
    print(f"  {name:28s} {s:6.1f} s")
print(f"  pipeline total [D]           {tot:6.1f} s = {tot / 60:.1f} min")
old_usd = 180_000 * IN_USD + (OUT_NEED + PREAMBLE) * OUT_USD
new_in = 8_000 + 8 * 12_000 + 16_000 + 16_000
new_out = 1_500 + 8 * 1_800 * 1.2 + 350 + 14_400
chk = 8 * 1.2 * (12_000 * IN_USD + 400 * OUT_USD) * SMALL
new_usd = new_in * IN_USD + new_out * OUT_USD + chk
print(f"tokens in: one call 180,000; pipeline {new_in:,} [D]")
print(f"$ per report [D]: one call {old_usd:.2f}; pipeline "
      f"{new_usd:.2f} (checker {chk:.2f})")
EDITOR_USD_H = 60                    # [A] editor cost per hour
print(f"editor time 45 -> 15 min [A]: saves "
      f"${EDITOR_USD_H * 30 / 60:.2f} per report, against "
      f"${new_usd - old_usd:.2f} more in model calls")
print("sensitivity: one-call contradiction rate [S], stale share x "
      "pick rate")
for s in (0.03, 0.055, 0.10):
    row = [contradiction_rate(s, p, random.Random(1), n=1000)
           for p in (0.1, 0.2, 0.4)]
    print(f"  stale {s:5.1%}: pick 10%, 20%, 40%: " +
          "  ".join(f"{v:5.1f}%" for v in row))
PEAK = 4                             # [A] busiest hour vs average
print("scaling 250 -> 25,000 reports a week [D] (1x, 10x, 40x, 100x)")
for w in (250, 2_500, 10_000, 25_000):
    calls = w * (1 + 8 * 1.2 + 8 * 1.2 + 2) / (7 * 24 * 60)
    print(f"  {w:6,}/week: {calls:6.2f} calls a minute on average, "
          f"{calls * PEAK:7.1f} at peak, ${w * new_usd:9,.0f} a week, "
          f"editor {w * 15 / 60:7,.0f} h a week")
