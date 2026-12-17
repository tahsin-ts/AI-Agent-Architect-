# Scale and cost of the production agent at 1x, 3x and 10x. [S] from the simulated week (sim.py),
# [A] assumptions stated here, [D] derived.
import json
rows = [r for r in json.load(open("out/week.json")) if r["design"] == "production"]
jobs = len(rows)                                          # 900 a week [S]
wait_s = sum(r["seconds"] for r in rows) / jobs           # waiting on the page, per job [S]
stops = sum(r["outcome"] != "booked_ok" for r in rows) / jobs
CALLS, CALL_S, PRICE = 5, 2.0, 0.006      # model calls per job, seconds each, $ per call [A]
LOAD_S = 3.0                               # page loads per job, seconds [A]
job_s = wait_s + CALLS * CALL_S + LOAD_S
print(f"jobs/week {jobs} [S]; page wait {wait_s:.2f} s/job [S]; job {job_s:.1f} s [D]; stopped {stops:.1%} [S]")
print(f"{'x':>3} {'jobs/wk':>8} {'peak/h':>7} {'browsers':>9} {'stops/wk':>9} {'$/month':>8}")
for x in (1, 3, 10):
    j = jobs * x; peak = 3 * j / (5 * 10)                 # 5 days x 10 h, peak = 3 x mean [A]
    slots = peak * job_s / 3600
    print(f"{x:>3} {j:>8} {peak:>7.0f} {slots:>9.1f} {round(j * stops):>9} {j * CALLS * PRICE * 4.33:>8.0f}")
