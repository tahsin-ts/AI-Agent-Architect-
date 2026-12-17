# Q3: one base model, 40 tenants. A batch mixes tenants: one big
# base matmul for every row, then each tenant's low-rank update on
# its own rows. Adapters live in a few GPU slots (LRU on a miss).
from collections import OrderedDict
import numpy as np

def make_adapters(T, D, R, seed=5):
    rng = np.random.default_rng(seed)
    return {t: (rng.normal(0, .02, (R, D)), rng.normal(0, .02, (D, R)))
            for t in range(T)}

def forward_mixed(X, tenants, W, adapters, scale=2.0):
    Y = X @ W.T                          # shared by every row
    for t in np.unique(tenants):
        rows = tenants == t
        A, B = adapters[t]
        Y[rows] += scale * (X[rows] @ A.T) @ B.T
    return Y

def forward_merged(X, tenants, W, adapters, scale=2.0):
    """Reference: what 40 merged copies of W would compute."""
    Y = np.empty((len(X), W.shape[0]))
    for t in np.unique(tenants):
        rows = tenants == t
        A, B = adapters[t]
        Y[rows] = X[rows] @ (W + scale * B @ A).T
    return Y

def zipf(T, s=1.1):
    p = 1 / np.arange(1, T + 1) ** s
    return p / p.sum()

def cache_run(slots, T=40, n=20000, s=1.1, seed=6):
    """Counts adapter loads for n requests with skewed traffic."""
    cache, loads = OrderedDict(), 0
    rng = np.random.default_rng(seed)
    for t in rng.choice(T, n, p=zipf(T, s)):
        if t in cache:
            cache.move_to_end(t)
            continue
        loads += 1
        cache[t] = True
        if len(cache) > slots:
            cache.popitem(last=False)
    return loads
