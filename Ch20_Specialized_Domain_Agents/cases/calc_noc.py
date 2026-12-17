"""Scenario 03 worked numbers (Kestrel Telecom, fictional). [A] assumed, [D] derived.
Run: python3 calc_noc.py > ../out/noc.txt"""
import math

ALARMS, DEDUP, INCIDENTS, TICKETS = 42000, 9800, 1150, 310    # [A] the funnel per day
PRICE_IN, PRICE_OUT = 3e-6, 15e-6                               # [A] $ per token
PER_ALARM = (1200, 150)                                         # [A] tokens to read one alarm
PER_INC = (9000, 800)                                           # [A] tokens to explain one incident (evidence)
STORM = 2300                                                    # [A] alarms from one fibre cut, mostly in 10 min
GLANCE_MIN, READ_MIN = 0.5, 2.0                                 # [A] minutes per alarm today; per agent summary
SHIFT_ENG, SHIFT_H = 24, 8                                      # [A]
MULTI_SITE = 0.04                                               # [A] share of incidents that are multi-site
MTTD0, MTTD1 = 22, 6                                            # [A] median minutes to a ticket, today / target
SITES_PER_MULTI = 18                                            # [A] sites in a typical multi-site incident
RESET_OK, RESETS = 0.6, 90                                      # [A] resets that clear the fault; resets a day

def cost(n, tok):
    return n * (tok[0] * PRICE_IN + tok[1] * PRICE_OUT)

print("== 1. Where the model runs")
print(f"model on every raw alarm: {ALARMS:,} calls a day, ${cost(ALARMS, PER_ALARM):,.0f} a day")
print(f"model per incident after rules: {INCIDENTS:,} calls a day, ${cost(INCIDENTS, PER_INC):,.0f} a day")
print(f"storm: one fibre cut gives {STORM:,} alarms in about 10 min = {STORM / 10:.0f} model calls a minute "
      f"if per alarm; 1 call if per incident")

print("\n== 2. Engineer time per day")
h0 = DEDUP * GLANCE_MIN / 60
h1 = INCIDENTS * READ_MIN / 60
cap = SHIFT_ENG * SHIFT_H * 3
print(f"shift capacity {cap} engineer-hours a day (24 engineers, 3 shifts)")
print(f"sorting alarms today: {DEDUP:,} x {GLANCE_MIN} min = {h0:.1f} h ({h0 / cap:.0%} of capacity)")
print(f"reading incident summaries: {INCIDENTS:,} x {READ_MIN} min = {h1:.1f} h ({h1 / cap:.0%})")
print(f"hours back for fixing faults: {h0 - h1:.1f} a day")

print("\n== 3. What faster detection is worth")
multi = INCIDENTS * MULTI_SITE
sm = multi * SITES_PER_MULTI * (MTTD0 - MTTD1)
print(f"multi-site incidents a day {multi:.0f}; site-minutes saved a day {sm:,.0f} "
      f"({MTTD0} -> {MTTD1} min to a ticket, {SITES_PER_MULTI} sites each)")
print(f"last month's fibre cut: 140 sites x (22 - 6) min = {140 * (MTTD0 - MTTD1):,} site-minutes sooner")

print("\n== 4. One-click resets (Layer 3)")
print(f"resets a day {RESETS}; clear the fault {RESET_OK:.0%} = {RESETS * RESET_OK:.0f}; "
      f"field visits avoided {RESETS * RESET_OK:.0f}")
for per_hour in (5, 10, 20):
    print(f"  rate limit {per_hour}/hour: at most {per_hour * 24} resets a day; "
          f"worst case sites touched by a bad rule in one hour: {per_hour}")

print("\n== 5. Scaling to 10x and 100x sites")
print(f"{'x':>4} {'sites':>9} {'alarms/day':>11} {'incidents':>10} {'raw alarms/min peak':>20} "
      f"{'incident calls/min peak':>24} {'$ per day':>10} {'summaries h/day':>16}")
for x in (1, 10, 100):
    inc = INCIDENTS * x
    peak = inc / 1440 * 3                  # [A] busiest hour is 3x the average
    print(f"{x:>4} {18000 * x:>9,} {ALARMS * x:>11,} {inc:>10,} {ALARMS * x / 1440 * 3:>20,.0f} "
          f"{peak:>24.1f} {cost(inc, PER_INC):>10,.0f} {inc * READ_MIN / 60:>16,.0f}")

print("\n== 6. Sensitivity: alarms left for people, by how much the rules remove")
print("dedupe keeps  grouping ratio  incidents  engineer h/day")
for keep, ratio in ((0.30, 8.5), (0.23, 8.5), (0.23, 5.0), (0.15, 8.5)):
    inc = ALARMS * keep / ratio
    print(f"{keep:>11.0%} {ratio:>15.1f} {inc:>10,.0f} {inc * READ_MIN / 60:>15.1f}")
