# 5.7: three ways to serve 40 tenants' styles. A merged: each
# tenant is its own deployment of W + s*B@A. B pool: one base,
# adapters hot-swapped (5.3-5.5). C hybrid: the biggest tenants
# merged, the long tail on the pool.
# [A] assumed, [M] measured here, [D] derived.
import math
from serve import zipf, cache_run

T, PEAK = 40, 400     # [A] tenants; requests/s at peak, all tenants
PER_GPU = 40          # [A] requests/s one replica serves, plain base
LORA_LOSS = 0.15      # [A] throughput lost to mixed-adapter batches
GPU_H, H = 2.50, 730  # [A] $ per GPU hour; hours a month
MIN_REP = 2           # [A] replicas per deployment, for availability
share = zipf(T)       # [M] same skew as serve.py: top 5 send 59%

def merged(tenants):
    return sum(max(MIN_REP, math.ceil(PEAK * share[t] / PER_GPU))
               for t in tenants)

def pool(tenants):
    load = PEAK * sum(share[t] for t in tenants)
    per = PER_GPU * (1 - LORA_LOSS)
    return max(MIN_REP, math.ceil(load / per) + 1)   # +1 spare

def row(name, gpus, cold, note):
    print(f"{name:<27}{gpus:>5}{gpus * GPU_H * H:>10,.0f}"
          f"{cold:>12}  {note}")

print(f"{'design':<27}{'GPUs':>5}{'$/month':>10}{'cold start':>12}")
row("A merged, one per tenant", merged(range(T)), "~8 s [A]",
    "16 GB copy per tenant")
row("B one base + hot-swap", pool(range(T)), "~0.04 s [A]",
    "84 MB adapter read")
for k in (3, 5):
    g = merged(range(k)) + pool(range(k, T))
    row(f"C hybrid: top {k} merged", g, "mixed",
        f"top {k} send {share[:k].sum():.0%}")
hits = [s for s in range(1, T + 1)
        if 1 - cache_run(s) / 20000 >= 0.99]
print("pool slots for 99% hits:", hits[0] if hits else T)
print(f"new tenant: A adds {MIN_REP} GPUs "
      f"(${MIN_REP * GPU_H * H:,.0f}/month); B adds an 84 MB file")
for loss in (0.05, 0.15, 0.30):
    g = max(MIN_REP, math.ceil(PEAK / (PER_GPU * (1 - loss))) + 1)
    print(f"batching loss {loss:.0%}: pool needs {g} GPUs "
          f"(${g * GPU_H * H:,.0f})")
