"""Step 8: what breaks first at 10x and 100x. [D] data from Q1,
[M] measured in this folder, [A] assumption to confirm."""
DAY = 3000 / 90                       # [D] changes a day today
CALLS = 10 / 7                        # [M] router, compare_designs
TOK_IN_FULL, TOK_IN_SCOPED = 3200, 1200   # [A] per call
TOK_OUT = 600                         # [A] per call
PRICE_IN, PRICE_OUT = 3 / 1e6, 15 / 1e6   # [A] $ per token
GATE_S = 0.004                        # [M] perf.py, 800 VLANs
PUSH_S = 90                           # [A] push 30 s + checks 60 s
PEAK = 0.20                           # [A] share of a day in 1 hour
MIX = {"LOW": 0.60, "MEDIUM": 0.32, "HIGH": 0.08}  # [A]
REVIEW_MIN = {"LOW": 1, "MEDIUM": 4, "HIGH": 20}   # [A]

def row(scale):
    n = DAY * scale
    calls = n * CALLS
    cost = calls * (TOK_IN_SCOPED * PRICE_IN + TOK_OUT * PRICE_OUT)
    full = calls * (TOK_IN_FULL * PRICE_IN + TOK_OUT * PRICE_OUT)
    peak = n * PEAK / 3600                  # changes a second
    pushing = peak * PUSH_S                 # Little's law, L = lW
    review = {k: n * MIX[k] * REVIEW_MIN[k] / 60 for k in MIX}
    return n, calls, cost, full, pushing, review

print(f"{'':28}{'today':>10}{'10x':>10}{'100x':>10}")
rows = [row(s) for s in (1, 10, 100)]
def line(label, vals, fmt):
    print(f"{label:28}" + "".join(f"{fmt.format(v):>10}"
                                  for v in vals))
line("changes a day", [r[0] for r in rows], "{:,.0f}")
line("model calls a day", [r[1] for r in rows], "{:,.0f}")
line("model $ a day, scoped", [r[2] for r in rows], "${:,.2f}")
line("model $ a day, full config", [r[3] for r in rows], "${:,.2f}")
line("gate CPU s a day", [r[0] * GATE_S * CALLS for r in rows],
     "{:,.1f}")
line("pushes in flight, peak", [r[4] for r in rows], "{:,.1f}")
line("reviewer h a day, MEDIUM", [r[5]["MEDIUM"] for r in rows],
     "{:,.1f}")
line("CAB h a day, HIGH", [r[5]["HIGH"] for r in rows], "{:,.1f}")

print("\nSensitivity at 10x: share of HIGH-risk changes")
for high in (0.04, 0.08, 0.16):
    h = DAY * 10 * high * REVIEW_MIN["HIGH"] / 60
    print(f"  HIGH {high:4.0%}: CAB {h:5.1f} h a day "
          f"({h / 6:4.1f} people at 6 h)")
