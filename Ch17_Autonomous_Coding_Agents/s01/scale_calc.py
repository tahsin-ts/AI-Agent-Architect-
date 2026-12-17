# Step 8: scaling the Fixer. Labels: [A] assumption, [D] vendor documentation,
# [S] from the Step 7 simulation or perf.py, [M] measured by Kestrel.
import json
from collections import defaultdict
from sim import WEIGHTS, KIND

rows = json.load(open("out/sim_rows.json"))
P = [r for r in rows if r["design"] == "production"]
T0 = [r for r in rows if r["design"] == "today"]
n = len(P)
calls = sum(r["calls"] for r in P) / n
USD_CALL, RUNNER_MIN, CONTAINER_S, TEST_S = 0.04, 0.008, 20, 45
SOLVED = sum(r["claim"] == "SOLVED" for r in P) / n
RUNS_PER_TASK = calls + 1                      # one test run per patch plus the first run

def line(label, value, tag):
    print(f"  {label:60} {value:>14} {tag}")

print("Today")
line("Fixer tasks per week", "300", "[M]")
line("model calls per task, production Fixer", f"{calls:.2f}", "[S]")
line("test runs per task (one per patch + first run)", f"{RUNS_PER_TASK:.2f}", "[S]")
line("container start per test run", f"{CONTAINER_S} s", "[A]")
line("real test suite of one service, per run", f"{TEST_S} s", "[A]")
line("CI minutes per task", f"{RUNS_PER_TASK * (CONTAINER_S + TEST_S) / 60:.1f}", "[S]")
line("model price per call (about 6k tokens in, 1k out)", f"${USD_CALL}", "[A]")
line("CI runner price per minute", f"${RUNNER_MIN}", "[D]")
cost = RUNS_PER_TASK * (CONTAINER_S + TEST_S) / 60 * RUNNER_MIN + calls * USD_CALL
line("cost per task (model + CI)", f"${cost:.3f}", "[S]")
line("share solved and kept", f"{SOLVED:.1%}", "[S]")
line("cost per kept fix", f"${cost / SOLVED:.3f}", "[S]")
print("Scaling table: 1x / 3x / 10x")
for m in (1, 3, 10):
    t = 300 * m
    peak = t / 40 * 3                          # 40 work hours, busiest hour 3x the mean [A]
    busy = peak * RUNS_PER_TASK * (CONTAINER_S + TEST_S) / 3600
    line(f"{m}x: tasks per week", f"{t:,}", "[A]")
    line(f"{m}x: busiest hour (3x the mean)", f"{peak:.1f} per hour", "[A]")
    line(f"{m}x: sandboxes busy at once at that hour", f"{busy:.1f}", "[S]")
    line(f"{m}x: stopped tasks for a person per week", f"{(1 - SOLVED) * t:.0f}", "[S]")
    line(f"{m}x: spend per month (model + CI)", f"${cost * t * 52 / 12:,.0f}", "[S]")

print("Sensitivity: share of tasks whose visible test is too weak (T7 shape) [S]")
by = defaultdict(lambda: defaultdict(list))
for r in rows:
    by[r["design"]][r["task"]].append(r)
rate = {d: {t: (sum(x["claim"] in ("GREEN", "SOLVED") and not x["hidden"] for x in v) / len(v),
                sum(x["claim"] in ("GREEN", "SOLVED") and x["hidden"] for x in v) / len(v))
            for t, v in tasks.items()} for d, tasks in by.items()}
for share in (0.05, 0.09, 0.20):
    w = dict(WEIGHTS)
    rest = 1 - w["T7"]
    w = {t: (share if t == "T7" else v * (1 - share) / rest) for t, v in w.items()}
    for d in ("today", "production"):
        fg = sum(w[t] * rate[d][t][0] for t in w) * 300
        kept = sum(w[t] * rate[d][t][1] for t in w) * 300
        line(f"T7 share {share:.0%}, {d}: false green / kept a week", f"{fg:.0f} / {kept:.0f}", "[S]")
