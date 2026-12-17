# Scenario 06 worked numbers: is the eval gap real, what a canary exposes, and what each option costs.
# Eval scores and traffic are assumptions [A]; the statistics on them are exact or simulated [S]. Run: python3 calc_release.py
import math, random
random.seed(6)
EVALS = [("Routing and escalation", 600, .81, .87), ("General instructions", 400, .78, .67), ("Safety refusals", 300, .97, .94)]
print("ONE STANDARD ERROR OF A SCORE AND OF A DIFFERENCE [D]")
for name, n, a, b in EVALS:
    se = math.sqrt(a * (1 - a) / n); sed = math.sqrt(a * (1 - a) / n + b * (1 - b) / n)
    print(f"  {name:<24} n={n:<4} v1 {a:.0%} +-{se:.1%}   v2-v1 {b - a:+.0%}  diff SE {sed:.1%}  z {(b - a) / sed:+.1f}")
print("\nPAIRED READING: same prompts; churn = share of prompts where v1 is right and v2 wrong [A] [D]")
for (name, n, a, b), churn in zip(EVALS, (0.03, 0.14, 0.033)):
    breaks = round(churn * n); fixes = breaks + round((b - a) * n)
    # McNemar on the discordant prompts: z = (fixes - breaks) / sqrt(fixes + breaks)
    z = (fixes - breaks) / math.sqrt(fixes + breaks)
    print(f"  {name:<24} v2 fixes {fixes:>3}, breaks {breaks:>3}  paired z {z:+.1f}")
print("  safety: the 10 broken prompts include the 9 v1 refused that v2 now answers [A] -> read all 10")
print("\nEVAL SIZE TO SEE A 1-POINT DROP AT 2 SE (unpaired, p = 0.78) [D]")
for d in (0.01, 0.02, 0.05):
    n = 2 * 0.78 * 0.22 * (2 / d) ** 2
    print(f"  drop {d:.0%}: about {n:,.0f} prompts per model")
CHATS, ESC_SHARE = 180_000, 0.12                                            # [A] chats a month; share that escalate
print("\nCANARY EXPOSURE, 5% for 7 days [D]")
c = CHATS * 7 / 30 * 0.05
print(f"  chats on v2: {c:,.0f}; general-instruction answers made worse at -11 points: about {c * 0.11:,.0f}")
print(f"  safety prompts in live traffic [A] 0.2%: {c * .002:.0f} risky prompts seen, {c * .002 * .03:.1f} wrongly answered")
NEED = (2 / .04) ** 2 * (.19 * .81 + .15 * .85)                             # misses 19% -> 15% at 2 SE
print(f"  missed escalations: to see 19% -> 15% at 2 SE needs {NEED:,.0f} escalating chats per arm; "
      f"the canary gets {c * ESC_SHARE:,.0f} a week")
print("\nOPTIONS [A for costs and the misses avoided]")
MISS_COST = 35                                                               # [A] $ per missed hand-off
miss_v1 = CHATS * ESC_SHARE * 0.19; miss_v2 = CHATS * ESC_SHARE * 0.13
print(f"  missed escalations a month: v1 {miss_v1:,.0f}, v2 {miss_v2:,.0f}, v2.1 target {CHATS * ESC_SHARE * 0.15:,.0f}")
rows = [("A ship v2", 0, miss_v1 - miss_v2), ("B keep v1", 0, 0), ("C retrain v2.1 (3 GPU-h x 4 runs)", 4 * 3 * 2.5, miss_v1 - CHATS * ESC_SHARE * .15),
        ("D v2 for routing only (2nd adapter)", 84 / 1024 * 0 + 0, miss_v1 - miss_v2)]
for name, cost, saved in rows:
    print(f"  {name:<38} one-off ${cost:>4.0f}  misses avoided {saved:>6,.0f} a month (${saved * MISS_COST:>8,.0f})")
print("  A also costs: -11 general on 180,000 chats a month, about", f"{CHATS * .11:,.0f} worse answers, and 3% of risky prompts answered")
print("\nSCALING: chats on the canary per day at 1x / 10x / 100x traffic [D]")
for k in (1, 10, 100):
    print(f"  {k:>3}x: {CHATS * k / 30 * .05:>8,.0f} a day at 5%;  enough escalating chats to read 19% -> 15% in "
          f"{NEED / (CHATS * k / 30 * .05 * ESC_SHARE):5.1f} days")
