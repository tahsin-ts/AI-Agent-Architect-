"""Scenario 04 worked numbers (fictional online retailer). [A] assumed, [D] derived, [S] seeded simulation.
Run: python3 calc_oncall.py > ../out/oncall.txt"""
import math, random, statistics

PAGES, RUNBOOK, T1_SHARE, NIGHT = 1200, 0.62, 0.5, 0.40    # [A] pages a month; share ending in a runbook;
                                                            # share of those that are T1 on opted-in services; at night
TODAY = {"page reaches a person": 8.0, "log in, find evidence": 14.0, "pick the runbook": 8.0, "run and watch": 8.0}
AGENT_T1 = {"evidence (parallel, time-boxed)": 1.0, "diagnose (1-2 model calls)": 0.5, "policy check": 0.0,
            "action": 1.0, "verify window": 5.0}
APPROVE_MIN = 6.0                                          # [A] median wait for the on-call's yes on T2
TOK_IN, TOK_OUT, P_IN, P_OUT = 20000, 1500, 3e-6, 15e-6    # [A] tokens per incident, price per token

print("== 1. Where the 38 minutes go, and what the agent changes")
for k, v in TODAY.items():
    print(f"  today  {k:<28} {v:>5.1f} min")
print(f"  today total {sum(TODAY.values()):.1f} min (team estimate of the median)")
t1 = sum(AGENT_T1.values())
for k, v in AGENT_T1.items():
    print(f"  agent  {k:<28} {v:>5.1f} min")
print(f"  T1 total {t1:.1f} min; T2 total {t1 + APPROVE_MIN:.1f} min (adds the on-call's yes)")

print("\n== 2. Pages a month")
rb = PAGES * RUNBOOK; t1n = rb * T1_SHARE
print(f"runbook pages {rb:.0f}; T1 on opted-in services {t1n:.0f}; night wake-ups avoided {t1n * NIGHT:.0f}")
print(f"minutes of impact saved a month on T1 incidents: {t1n:.0f} x ({sum(TODAY.values()):.1f} - {t1:.1f}) = "
      f"{t1n * (sum(TODAY.values()) - t1):,.0f}")
print(f"model cost a month: {PAGES} incidents x ${TOK_IN * P_IN + TOK_OUT * P_OUT:.3f} = "
      f"${PAGES * (TOK_IN * P_IN + TOK_OUT * P_OUT):.0f}")

print("\n== 3. Budgets turn the worst case into a number")
for per_hour in (10, 20, 40):
    print(f"  fleet budget {per_hour}/hour: worst case actions in one bad hour {per_hour}; in a night (9 h) "
          f"{per_hour * 9}")
print("  per service: 1 action per 15 min and 2 repeats per 6 h -> at most 2 restarts before a person sees it")

print("\n== 4. Verify window: unnecessary rollbacks against time to mitigate [S]")
random.seed(4)
# after a good fix, the 1-minute error rate is noisy around 0.5% with spikes; the verifier rolls back if the
# median over the window is above 1.0% (the SLO line); the median ignores single spikes. 20,000 seeded good fixes per window length.
def false_rollbacks(win, n=20000):
    bad = 0
    for _ in range(n):
        xs = [max(0.0, random.gauss(0.5, 0.35) + (3.0 if random.random() < 0.04 else 0)) for _ in range(win)]
        bad += statistics.median(xs) > 1.0
    return bad / n
print("window min  good fixes rolled back  T1 minutes to mitigate")
for win in (1, 2, 3, 5, 10):
    print(f"{win:>10} {false_rollbacks(win):>22.1%} {t1 - 5.0 + win:>22.1f}")

print("\n== 5. Scaling to 3,000 services in 6 regions")
print(f"{'x':>4} {'services':>9} {'pages/month':>12} {'T1 actions/month':>17} {'avg/hour':>9} {'peak/hour':>10} "
      f"{'model $/month':>14}")
for x in (1, 10, 100):
    t1m = t1n * x
    print(f"{x:>4} {300 * x:>9,} {PAGES * x:>12,} {t1m:>17,.0f} {t1m / 720:>9.1f} {t1m / 720 * 4:>10.1f} "
          f"{PAGES * x * (TOK_IN * P_IN + TOK_OUT * P_OUT):>14,.0f}")
print("peak/hour assumes the busiest hour is 4x the average [A]; a fleet budget of 20/hour binds at 10x")

print("\n== 6. Correlated failures: many services alert at once")
for n in (3, 10, 40):
    print(f"  {n} services alert within 5 min: single-service actions would use {min(n, 20)} of the 20/hour "
          f"budget -> {'act per service' if n < 5 else 'stop actions, page the incident lead'}")
