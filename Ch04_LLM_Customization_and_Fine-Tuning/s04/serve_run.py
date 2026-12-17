# Step 5.3 run: a mixed batch checked against merged weights, timings, and the adapter cache.
import time
import numpy as np
from serve import make_adapters, forward_mixed, forward_merged, cache_run, zipf

D, R, T = 1024, 16, 40
rng = np.random.default_rng(5)
W = rng.normal(0, 1 / np.sqrt(D), (D, D)); AD = make_adapters(T, D, R)
X = rng.normal(0, 1, (256, D)); ten = rng.integers(0, T, 256)
diff = np.abs(forward_mixed(X, ten, W, AD) - forward_merged(X, ten, W, AD)).max()
print(f"batch of 256 requests from {len(np.unique(ten))} tenants; max |mixed - merged| = {diff:.1e}")
def timed(f, n=20):
    f(); t0 = time.perf_counter()
    for _ in range(n): f()
    return (time.perf_counter() - t0) / n * 1000
one = np.zeros(256, dtype=int)
print(f"time per batch of 256, one {D}x{D} layer in NumPy on this CPU:")
print(f"  base weight only           {timed(lambda: X @ W.T):.2f} ms")
print(f"  base + one tenant adapter  {timed(lambda: forward_mixed(X, one, W, AD)):.2f} ms")
print(f"  base + 40-tenant mix       {timed(lambda: forward_mixed(X, ten, W, AD)):.2f} ms")
for slots in [4, 8, 16, 40]:
    loads = cache_run(slots)
    print(f"{slots:>2} adapter slots: {loads:>5} loads per 20,000 requests ({1 - loads / 20000:.1%} hits)")
print(f"top 5 tenants send {zipf(T)[:5].sum():.0%} of requests")
