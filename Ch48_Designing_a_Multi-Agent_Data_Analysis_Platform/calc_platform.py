"""Scenario 01 worked numbers: Analyst Desk as a routed multi-agent platform.
Labels: [A] assumed, [S] from the Scenario 02 runs, [D] derived here."""
DAY, HOURS, PEAK = 40_000, 10, 2.25          # [A] questions/day, busy hours, peak/avg
MIX = {"lookup": 0.60, "adhoc": 0.25, "analysis": 0.10, "chart": 0.05}   # [A]
REPEAT = 0.35                                 # [A] share answered from cache
BIG = (3e-6, 15e-6); SMALL = (0.25e-6, 1.25e-6)   # [A] $ per token in, out
TRIES = 1.62                                  # [S] SQL tries per question (Scenario 02)
WH, CTRL = 0.8, 0.3                           # [A] warehouse and control query, s
# calls: (model, tokens in, tokens out, seconds)                          [A]
ROUTER = ("small", 400, 20, 0.3)
PLANNER = ("big", 3_000, 300, 2.0)
SQL = ("big", 6_000, 400, 2.5)
CELL = ("big", 5_000, 600, 2.5)               # notebook agent, one call per cell
CHART = ("small", 1_500, 300, 1.1)
COMPOSE = ("small", 2_000, 200, 0.8)
SEM_API, RETRIEVE, SANDBOX_CELL, CELLS = 0.6, 0.2, 4.0, 3   # [A]
PROTO = (120_000, 1_000)                      # [A] prototype tokens in, out (big)

def cost(call, n=1.0):
    m, tin, tout, _ = call
    pin, pout = BIG if m == "big" else SMALL
    return n * (tin * pin + tout * pout)

def route(name):
    """Cost $, mean seconds, big-model calls, big tokens, warehouse queries."""
    sql = (cost(SQL, TRIES), TRIES * (SQL[3] + WH + CTRL), TRIES, TRIES * 6_400, TRIES * 2)
    parts = {"lookup": [(cost(ROUTER), ROUTER[3], 0, 0, 0), (0, SEM_API, 0, 0, 1),
                        (cost(COMPOSE), COMPOSE[3], 0, 0, 0)],
             "adhoc": [(cost(ROUTER), ROUTER[3], 0, 0, 0), (0, RETRIEVE, 0, 0, 0), sql,
                       (cost(COMPOSE), COMPOSE[3], 0, 0, 0)],
             "analysis": [(cost(ROUTER), ROUTER[3], 0, 0, 0), (cost(PLANNER), PLANNER[3], 1, 3_300, 0),
                          (0, RETRIEVE, 0, 0, 0), sql,
                          (cost(CELL, CELLS), CELLS * (CELL[3] + SANDBOX_CELL), CELLS, CELLS * 5_600, 0),
                          (cost(CHART), CHART[3], 0, 0, 0), (cost(COMPOSE), COMPOSE[3], 0, 0, 0)],
             "chart": [(cost(ROUTER), ROUTER[3], 0, 0, 0), (cost(CHART), CHART[3], 0, 0, 0),
                       (cost(COMPOSE), COMPOSE[3], 0, 0, 0)]}[name]
    return tuple(sum(p[i] for p in parts) for i in range(5))

R = {k: route(k) for k in MIX}
proto_usd = PROTO[0] * BIG[0] + PROTO[1] * BIG[1]
print("per route [D]       $ per q   mean s  big calls  big tokens  WH queries")
for k, (usd, s, calls, tok, whq) in R.items():
    print(f"  {k:<16}{usd:>9.4f}{s:>9.1f}{calls:>11.2f}{tok:>12,.0f}{whq:>12.2f}")
blend = lambda i: sum(MIX[k] * R[k][i] for k in MIX)
usd_q = (1 - REPEAT) * blend(0)
print(f"prototype: ${proto_usd:.4f} a question, ${DAY * proto_usd:,.0f} a day [D]")
print(f"routed, before cache: ${blend(0):.4f}; after {REPEAT:.0%} cache hits: ${usd_q:.4f} "
      f"a question, ${DAY * usd_q:,.0f} a day [D]")
print(f"context per SQL call: 6,000 tokens instead of {PROTO[0]:,} ({6_000 / PROTO[0]:.0%}) [A]")
ACC = {"lookup": 0.99, "adhoc": 0.88, "analysis": 0.80, "chart": 0.95}    # [A]
print(f"expected accuracy on the gold set: {sum(MIX[k] * ACC[k] for k in MIX):.1%} [D] "
      f"(route accuracies assumed)")

print("\nscaling [D]")
CAP_RPM, CAP_TPM, SLOTS, SESS = 4_000, 2_000_000, 64, 300   # [A]
print(f"{'x':>4}{'peak q/s':>10}{'big RPM':>9}{'big TPM':>11}{'WH busy':>9}"
      f"{'sandbox':>9}{'$/day':>10}")
first = None
for x in (1, 10, 100):
    lam = DAY * x / (HOURS * 3600) * PEAK * (1 - REPEAT)        # misses per s
    rpm = lam * blend(2) * 60
    tpm = lam * blend(3) * 60
    wh = lam * blend(4) * ((WH + CTRL) / 2)                     # Little's law
    sbx = lam * MIX["analysis"] * CELLS * SANDBOX_CELL           # busy sandboxes
    print(f"{x:>4}{lam / (1 - REPEAT):>10.1f}{rpm:>9.0f}{tpm:>11,.0f}{wh:>9.1f}{sbx:>9.1f}"
          f"{DAY * x * usd_q:>10,.0f}")
    if x == 1:
        lim = {"big RPM": CAP_RPM / rpm, "big TPM": CAP_TPM / tpm, "warehouse slots": SLOTS / wh,
               "sandbox sessions": SESS / sbx}
first = min(lim, key=lim.get)
print("headroom at 1x: " + ", ".join(f"{k} {v:.0f}x" for k, v in lim.items()))
print(f"first limit: {first} at {lim[first]:.0f}x")

print("\nsensitivity: $ per question by lookup share and cache hits [D]")
print("  lookup share    no cache   35% hits   60% hits")
other = {k: MIX[k] / (1 - MIX["lookup"]) for k in MIX if k != "lookup"}
for share in (0.40, 0.60, 0.75):
    base = share * R["lookup"][0] + (1 - share) * sum(other[k] * R[k][0] for k in other)
    print(f"  {share:>11.0%}" + "".join(f"{base * (1 - h):>11.4f}" for h in (0, 0.35, 0.60)))
