# Step 8: how much work the gateway itself adds. Times the gateway's own Python code (gateway plus mock SDK) on the mock
# providers (no network), so it measures routing, quota, breaker and logging overhead only.
import time, tracemalloc
from providers import Nimbus, Corvid
from gateway import Gateway
from prod_gateway import ProdGateway
from traffic import traffic, MSGS

def bench(cls, n_events):
    ev = traffic()[:n_events]
    gw = cls({"nimbus": Nimbus(outage=None), "corvid": Corvid()})
    t0 = time.perf_counter()
    for t, f, ten in ev:
        gw.call(f, ten, MSGS, 300, t)
    dt = time.perf_counter() - t0
    gw = cls({"nimbus": Nimbus(outage=None), "corvid": Corvid()})
    tracemalloc.start()                     # second pass: memory only
    for t, f, ten in ev:
        gw.call(f, ten, MSGS, 300, t)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return dt / len(ev) * 1e6, peak / len(ev)

if __name__ == "__main__":
    print(f"{'gateway':14} {'calls':>7} {'us per call':>12} {'bytes per call kept':>20}")
    for cls in (Gateway, ProdGateway):
        for n in (5_000, 30_000):
            us, b = min(bench(cls, n) for _ in range(3))
            print(f"{cls.__name__:14} {n:7,} {us:12.1f} {b:20.0f}")
    print("model latency for comparison: 1,310-6,350 ms per call (mock providers, from Step 7)")
