# Step 8: scaling the release path. Labels: [A] assumption, [D]
# documentation, [S] from the Step 7 simulation or perf.py, [M]
# measured by Halden after the rollout to all sites.
import json, sys; sys.path.append("../s04")
from minigraph import SqliteSaver
from effects import ERP, Mail
import deploy_sim

s = SqliteSaver()
th = deploy_sim.paused_runs(s, ERP(), Mail())
row = sum(len(json.dumps(s.latest(t)["state"])) for t in th) / len(th)
MIG_MS, REPLAY_MS, PG_MS = 0.018, 0.150, 2.0     # perf.py; Postgres [A]

def line(label, value, tag):
    print(f"  {label:58} {value:>14} {tag}")

print("Today (all sites)")
line("purchase requests per week", "2,400", "[M]")
line("runs waiting for a manager at any time", "150 to 250", "[M]")
line("runs waiting when release 2 shipped (Friday 17:00)", "212", "[M]")
line("graph releases per month", "2", "[A]")
line("releases that rename or remove a node", "1 in 4", "[A]")
line("size of a waiting run's state (deploy_sim.py)", f"{row:.0f} bytes",
     "[S]")
line("snapshots kept per migration (212 x size)",
     f"{212 * row / 1e3:.0f} KB", "[S]")
line("migration work per run (perf.py) + 2 Postgres writes",
     f"{MIG_MS + 2 * PG_MS:.1f} ms", "[S]")
line("migrating 212 runs in batches of 25",
     f"{212 * (MIG_MS + 2 * PG_MS) / 1e3:.1f} s", "[S]")
line("replay gate: 300 runs x 0.15 ms (recorded model output)",
     f"{300 * REPLAY_MS / 1e3:.2f} s", "[S]")
line("pinning instead: release 1 kept running until last answer",
     "109 h", "[S]")
line("pinning instead: over-budget POs issued", "36", "[S]")
line("versions live at once if every release pins (2 a month)",
     "2 to 3", "[A]")

print("Scaling table: 1x / 3x / 10x [A]")
for m in (1, 3, 10):
    waiting = 212 * m
    rec = 300 * m                                 # replay set grows
    line(f"{m}x: runs waiting at a release", f"{waiting:,}", "[A]")
    line(f"{m}x: migration time, one worker",
         f"{waiting * (MIG_MS + 2 * PG_MS) / 1e3:,.1f} s", "[S]")
    line(f"{m}x: replay set and gate time",
         f"{rec:,} / {rec * REPLAY_MS / 1e3:.2f} s", "[S]")
    line(f"{m}x: snapshot storage per release",
         f"{waiting * row / 1e3:,.0f} KB", "[S]")
    line(f"{m}x: over-budget POs if pinned (36 per 212)",
         f"{36 * m:,}", "[S]")

print("Sensitivity [S]")
for share in (0.1, 0.25, 0.5):
    budgets = {t: int(d * (1 - share)) for t, d in
               deploy_sim.TEAMS.items()}
    o = deploy_sim.deploy("migrate", budgets)
    p = deploy_sim.deploy("pin", budgets)
    line(f"budgets {share:.0%} lower: held (migrate) / over (pin)",
         f"{o['held']} / {p['over_budget_issued']}", "[S]")
