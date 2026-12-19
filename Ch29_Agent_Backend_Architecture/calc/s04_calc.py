# Scenario 4 numbers: one agent platform for Ledger, Payroll and Expenses,
# with delegated access. [A] assumed, [D] derived, [M] measured in the beta.
import math

ACCOUNTS = 1_400            # [D] business customers
PRODUCTS = ["Ledger", "Payroll", "Expenses"]
RUNS_DAY = {"Ledger": 25_200, "Payroll": 6_000, "Expenses": 14_000}  # [A]
TOOL_CALLS_RUN = 6          # [A]
PEAK = 3                    # [A] busiest hour vs average hour
RUN_WAIT_D = 14             # [D] a run may wait for approval this long
USER_TOKEN_H = 1            # [D] a signed-in session token lasts an hour

# the Expenses beta on the proposed platform, 3 weeks [M]
BETA = {
    "runs": 21_600,
    "tool calls": 412_000,
    "  made with the shared admin service account": 412_000,
    "tool calls whose account id came from the model": 412_000,
    "  that read another account's data": 2,
    "log lines holding a user's session token": 38_400,
    "customer API keys found in prompts or transcripts": 6,
    "runs failed: session token expired while waiting": 1_180,
    "Payroll tool slowdown: minutes Expenses runs queued": 47,
}

# the request path, p95 milliseconds [A]
HOPS_PLAN = [("edge", 4), ("agent service (all in one)", 8),
             ("product API", 60)]
HOPS_DESIGN = [("edge: sign-in check", 4), ("run service", 6),
               ("token exchange (cached keys)", 3), ("tool gateway", 5),
               ("product API", 60)]

SHARED = 64                 # [M] run slots in the beta's shared pool
CAPS = {"Ledger": 32, "Payroll": 24, "Expenses": 16}   # [D] bulkheads
TOOL_S, MODEL_S, MODEL_STEPS = 0.8, 4.0, 4             # [A] seconds
PAYDAY = 12                 # [A] Payroll's pay-day hour vs an average hour


def slots_busy(tool_s):
    """Run slots in use: arrivals a second x seconds a run holds a slot."""
    out = {}
    for p in PRODUCTS:
        peak = PAYDAY if p == "Payroll" else PEAK
        arr = RUNS_DAY[p] / 86_400 * peak
        hold = TOOL_CALLS_RUN * tool_s.get(p, TOOL_S) + MODEL_S * MODEL_STEPS
        out[p] = arr * hold
    return out


def blast():
    """Who is exposed if one credential leaks, and for how long."""
    return [
        ("shared admin service account", ACCOUNTS * len(PRODUCTS),
         "every account in 3 products", "until someone rotates it"),
        ("user session token in a log", 1, "one user, one account",
         f"{USER_TOKEN_H} h"),
        ("customer API key in a transcript", 1, "one account, all its scopes",
         "until the customer rotates it"),
        ("run token (design)", 1, "one run's tools, one account", "15 min"),
    ]


def pool_wait(slots, arrivals_s, service_s):
    """Queue grows when arrivals x service time exceed the slots."""
    busy = arrivals_s * service_s
    return busy, max(0.0, busy - slots)


def checks():
    calls_s = sum(RUNS_DAY.values()) * TOOL_CALLS_RUN / 86_400 * PEAK
    exchanges_s = sum(RUNS_DAY.values()) / 86_400 * PEAK * (1 + 95 / 900)
    return calls_s, exchanges_s


def revoked(ttl_h, per_month=310):
    """Hours a removed user's runs can still act, worst and on average."""
    return ttl_h, ttl_h / 2, per_month * ttl_h / 2


def show():
    print("== Expenses beta on the proposed platform (3 weeks) [M]")
    for k, v in BETA.items():
        print(f"  {k:<52} {v:>8,}")

    print("\n== If one credential leaks [D]")
    for name, n, who, how_long in blast():
        print(f"  {name:<34} accounts {n:>5,}  {who:<30} {how_long}")

    print("\n== Request path, p95 ms [A]")
    for label, hops in [("plan", HOPS_PLAN), ("design", HOPS_DESIGN)]:
        total = sum(ms for _, ms in hops)
        print(f"  {label:<7} {' + '.join(str(ms) for _, ms in hops):<24}"
              f" = {total} ms  ({len(hops)} hops)")
    added = sum(m for _, m in HOPS_DESIGN) - sum(m for _, m in HOPS_PLAN)
    print(f"  design adds {added} ms to a tool call; a model step takes "
          f"2,000 to 8,000 ms")

    print("\n== One slow Payroll tool and a shared pool, pay day [D]")
    for label, tool_s in [("normal pay day", TOOL_S),
                          ("Payroll tool times out", 30.0)]:
        busy = slots_busy({"Payroll": tool_s})
        print(f"  {label:<24} run slots busy {sum(busy.values()):>5.0f}"
              f" of {SHARED} shared"
              f"{'  -> every product queues' if sum(busy.values()) > SHARED else ''}")
    busy = slots_busy({"Payroll": 30.0})
    print("  with a pool per product (bulkheads):")
    for p in PRODUCTS:
        print(f"    {p:<9} slots {CAPS[p]:>3}  busy {busy[p]:>5.0f}"
              f"{'  -> only Payroll queues' if busy[p] > CAPS[p] else '  ok'}")
    open_ = slots_busy({"Payroll": 0.2})["Payroll"]
    print(f"  Payroll with a circuit breaker open (fail in 0.2 s, park"
          f" the run): busy {open_:.0f}")

    print("\n== Sign-in and token checks at the peak [D]")
    calls_s, ex_s = checks()
    print(f"  tool calls a second (all products)   {calls_s:>8,.1f}")
    print(f"  token exchanges a second             {ex_s:>8,.2f}"
          f"   (one per run, plus a refresh every 15 min)")
    print(f"  signature checks with cached keys: ~0.05 ms each [A];"
          f" key fetch once an hour per host")
    waits = RUN_WAIT_D * 24 / USER_TOKEN_H
    print(f"  a run waiting {RUN_WAIT_D} days outlives {waits:.0f} session"
          f" tokens; it needs its own grant")

    print("\n== Removed user, cached permissions [D]")
    for ttl in (24, 1, 0.25):
        worst, avg, hours = revoked(ttl)
        print(f"  refresh trusts a cache for {ttl:>5} h: worst {worst:>5} h,"
              f" average {avg:>5.2f} h, {hours:>6,.0f} user-hours a month")

    print("\n== Platform or three backends [A]")
    rows = [("Build now (engineer-weeks)", 34, 0, 12),
            ("Run each year (engineer-weeks)", 40, 3 * 26, 3 * 18),
            ("Fix one security rule", "once", "three times", "three times"),
            ("A platform outage stops", "all three", "one", "one")]
    print(f"  {'':<32}{'platform':>12}{'3 backends':>13}{'shared kit':>12}")
    for r in rows:
        print(f"  {r[0]:<32}{str(r[1]):>12}{str(r[2]):>13}{str(r[3]):>12}")

    print("\n== Scale [D]")
    print(f"  {'x':>3} {'runs/day':>10} {'tool calls/s':>13} "
          f"{'exchanges/s':>12} {'run slots, pay day':>19}")
    c, e = checks()
    base = sum(slots_busy({}).values())
    for x in (1, 3, 10):
        print(f"  {x:>3} {sum(RUNS_DAY.values()) * x:>10,} {c * x:>13,.1f}"
              f" {e * x:>12,.2f} {base * x * 1.3:>19,.0f}")
    print("  (run slots include 30% headroom [A])")

if __name__ == "__main__":
    show()
