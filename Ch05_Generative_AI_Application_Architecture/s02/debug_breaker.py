# Step 5.6: the debugging exercise. A refactor of Breaker.allow() (shown as BuggyBreaker) moves
# the breaker to half_open but forgets to let the probe through. Runs the Step 7 hour with the
# buggy and the fixed breaker and prints what the on-call engineer saw: the breaker events, log
# lines after Nimbus recovered, and the effect on calls, errors and cost.
import json
import gateway, simulate
from resilience import Breaker

from allow_fix import BuggyBreaker

def hour(breaker_cls):
    gateway.Breaker = breaker_cls
    try:
        return simulate.run("gateway")
    finally:
        gateway.Breaker = Breaker

def summary(name, recs, nim, cor, gw):
    after = [r for r in gw.log if r["t"] >= 1800]
    bad = [r for r in after if r["outcome"] in ("error", "queued")]
    print(f"== {name} ==")
    for p in ("nimbus", "corvid"):
        ev = gw.breakers[p].events
        print(f"{p} breaker: {len(ev)} changes, first {ev[:2]}, last {ev[-1:]}")
    print(f"after Nimbus recovered (minute 30-60): Nimbus calls {sum(1 for t, _ in nim.calls if t >= 1800):,}, "
          f"Corvid calls {sum(1 for t, _ in cor.calls if t >= 1800):,}, failed or queued {len(bad):,}")
    print(f"cost for the hour ${sum(r['cost_usd'] for r in gw.log):.2f}; "
          f"review summaries still queued at the end: {len(gw.queue):,}")
    return after

if __name__ == "__main__":
    recs, nim, cor, gw = hour(BuggyBreaker)
    after = summary("A. buggy allow()", recs, nim, cor, gw)
    print("\nlog lines at minute 42 (Nimbus has been healthy for 12 minutes):")
    for r in [r for r in after if 2520 <= r["t"] and r["tenant"] != "t-099"][:6]:
        print(" ", json.dumps({k: r[k] for k in ("t", "feature", "tenant", "outcome", "provider", "model", "tries", "latency_s")}))
    print()
    summary("B. fixed allow() (Q2)", *hour(Breaker))
