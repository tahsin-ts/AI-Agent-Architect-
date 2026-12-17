# Step 8: cost of serving many adapters from one base, on this CPU (NumPy, one 1024x1024 layer, r=16).
import hashlib, time
import numpy as np
from serve import make_adapters, forward_mixed

D, R, T = 1024, 16, 40
rng = np.random.default_rng(5); W = rng.normal(0, 1 / np.sqrt(D), (D, D)); AD = make_adapters(T, D, R)

def per_row(X, ten):                        # what a naive server does: one merged matmul per request
    return np.stack([X[i] @ (W + 2.0 * AD[t][1] @ AD[t][0]).T for i, t in enumerate(ten)])

def timed(f, n=5):
    f(); t0 = time.perf_counter()
    for _ in range(n): f()
    return (time.perf_counter() - t0) / n * 1000

print(f"{'batch':>6}{'base ms':>10}{'mixed ms':>10}{'overhead':>10}{'per-row merge ms':>18}")
for b in (64, 256, 1024):
    X = rng.normal(0, 1, (b, D)); ten = rng.integers(0, T, b)
    base, mixed = timed(lambda: X @ W.T), timed(lambda: forward_mixed(X, ten, W, AD))
    pr = timed(lambda: per_row(X, ten), n=1) if b <= 256 else float("nan")
    print(f"{b:>6}{base:>10.2f}{mixed:>10.2f}{mixed / base - 1:>10.0%}{pr:>18.1f}")
blob = rng.normal(0, 1, 84_000_000 // 4).astype(np.float32).tobytes()
t0 = time.perf_counter(); hashlib.sha256(blob).hexdigest(); h = time.perf_counter() - t0
t0 = time.perf_counter(); np.frombuffer(blob, np.float32).copy(); c = time.perf_counter() - t0
print(f"84 MB adapter: sha256 {h * 1000:.0f} ms, copy into memory {c * 1000:.0f} ms (both once per load)")
