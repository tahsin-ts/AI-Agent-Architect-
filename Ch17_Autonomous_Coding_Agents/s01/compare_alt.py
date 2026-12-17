# Compares the gate (today's loop + held-out-test gate) with the production Fixer on the same
# simulated week (out/sim_rows.json from sim.py). The gate's verdict is the row's hidden result,
# which is exactly what gate() computes for that run.
import json
from loop import naive
from mock_coder import MockCoder
from alt_gate import gate

rows = json.load(open("out/sim_rows.json"))
HUMAN_MIN = 15          # [A] minutes for a person to write held-out tests for one issue
USD_CALL = 0.04         # [A] per model call

def stats(name, rs, pr_rule):
    prs = sum(pr_rule(r) for r in rs)
    calls = sum(r["calls"] for r in rs)
    return name, prs, calls, round(USD_CALL * calls / prs, 3)

today = [r for r in rows if r["design"] == "today"]
prod = [r for r in rows if r["design"] == "production"]
out = [stats("today + gate", today, lambda r: r["claim"] == "GREEN" and r["hidden"]),
       stats("production Fixer", prod, lambda r: r["claim"] == "SOLVED")]
print(f"{'design':18} {'PRs (all correct)':>18} {'model calls':>12} {'$ per PR':>9}")
for n, p, c, u in out:
    print(f"{n:18} {p:>18} {c:>12} {u:>9}")
print(f"held-out tests the gate needs: one set per issue, {len(today)} a week x {HUMAN_MIN} min "
      f"= {len(today) * HUMAN_MIN / 60:.0f} person-hours a week [D from A]")
stopped = sum(r["claim"].startswith("STOPPED") for r in prod)
silent = sum(r["claim"] == "GREEN" and not r["hidden"] for r in today)
print(f"issues that end with no PR: gate {sum(not (r['claim'] == 'GREEN' and r['hidden']) for r in today)} "
      f"({silent} of them silently, the loop believed it was green); production {300 - out[1][1]} "
      f"({stopped} with a reason)")
files, claim, _, _ = naive("T2", MockCoder())
print(f"dry run, T2 median: today's loop says {claim}; gate says '{gate(files, 'T2', claim)}'")
