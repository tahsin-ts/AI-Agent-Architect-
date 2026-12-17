# Step 8: scaling the purchase-order runtime. Labels: [A] assumption,
# [D] vendor documentation, [S] from the Step 7 simulation or perf.py,
# [M] measured by Halden in the pilot.
import sim, po_agent

reqs = sim.requests()
B = sim.run_design("B", reqs)
C = sim.run_design("C", reqs)
A = sim.run_design("A", reqs)
n = len(reqs)
need = C["needs_manager"] / n                 # share over $5,000
amounts = [sim.amount_of(x) for _, x, _ in reqs]
avg_po = sum(amounts) / n
ROWS, BYTES = 976 / 200, 154                  # store.py, perf.py
WAIT_H, AWAY, ESC_H = 8, 0.06, 96

def line(label, value, tag):
    print(f"  {label:58} {value:>14} {tag}")

def week(mult):
    r = 200 * mult
    peak_h = r / 40 * 2                       # 40 work hours, 2x peak
    lam = r * need / 168                      # manager asks per hour
    paused = lam * WAIT_H + lam * AWAY * ESC_H
    return r, peak_h, paused

print("Today")
line("purchase requests per week", "200", "[M]")
line("share over the $5,000 limit (manager asks)", f"{need:.0%}", "[S]")
line("average order value", f"${avg_po:,.0f}", "[S]")
line("busiest hour: 200 / 40 work hours x 2", "10 per hour", "[A]")
line("manager answer time, typical", "8 h", "[A]")
line("managers away (answer only after escalation at 96 h)",
     "6%", "[M]")
r, ph, paused = week(1)
line("runs paused at once = asks/hour x (8 h + 6% x 96 h)",
     f"{paused:.1f}", "[S]")
line("checkpoint rows per run (store.py)", f"{ROWS:.1f}", "[S]")
line("bytes per checkpoint row (perf.py)", f"{BYTES}", "[S]")
line("checkpoint data per year", f"{200 * 52 * ROWS * BYTES / 1e6:.1f} MB",
     "[S]")
line("quotes in the blob store per year (30% x 300 KB)",
     f"{200 * 52 * 0.3 * 0.3:.0f} MB", "[A]")
line("runtime work per node (perf.py, in-memory sqlite)", "14 us",
     "[S]")
line("Postgres checkpoint commit", "2 ms", "[A]")
line("model call (extraction) / ERP call", "1.5 s / 0.8 s", "[A]")
line("worker busy per run: 1.5 + 0.8 + 6 x 0.002", "2.3 s", "[S]")
line("workers needed at the busy hour (10 x 2.3 s / 3600 s)",
     f"{10 * 2.3 / 3600:.3f}", "[S]")
line("workers deployed: 1 by load, 2 for failover", "2", "[A]")
line("model price per extraction", "$0.004", "[A]")
line("extraction calls per run: plain / graph", f"{A['model_calls'] / n:.2f}"
     f" / {C['model_calls'] / n:.2f}", "[S]")

print("Scaling table: 1x / 3x / 10x [A]")
for m in (1, 3, 10):
    r, ph, paused = week(m)
    line(f"{m}x: requests per week", f"{r:,}", "[A]")
    line(f"{m}x: busiest hour", f"{ph:.0f} per hour", "[A]")
    line(f"{m}x: runs paused at once", f"{paused:.0f}", "[S]")
    line(f"{m}x: checkpoint rows per day", f"{r / 7 * ROWS:,.0f}",
         "[S]")
    line(f"{m}x: checkpoint data per year",
         f"{r * 52 * ROWS * BYTES / 1e6:,.0f} MB", "[S]")
    line(f"{m}x: worker load at the busy hour",
         f"{ph * 2.3 / 3600:.2f}", "[S]")
    line(f"{m}x: model spend per month",
         f"${r * 52 / 12 * 0.004:,.2f}", "[S]")

print("Sensitivity: share of runs that lose their worker once [S]")
for rate in (0.01, 0.05, 0.30):
    rq = sim.requests(rate=rate)
    b, c = sim.run_design("B", rq), sim.run_design("C", rq)
    crashed = sum(1 for x in rq if x[2])
    line(f"crash rate {rate:.0%}: crashed runs / extra POs B / C",
         f"{crashed} / {b['pos'] - n} / {c['pos'] - n}", "[S]")
    line(f"crash rate {rate:.0%}: extra manager asks B / C",
         f"{b['asks'] - b['needs_manager']} / "
         f"{c['asks'] - c['needs_manager']}", "[S]")
line("money at risk per extra PO (average order)", f"${avg_po:,.0f}",
     "[S]")
