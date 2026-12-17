# The base model W and one tenant's data (invented): the tenant's house style is a rank-4 change to W.
import numpy as np
from lora import adam

def tenant_task(d=64, true_rank=4, n=600, seed=1):
    rng = np.random.default_rng(seed)
    W = rng.normal(0, 1 / np.sqrt(d), (d, d))
    dW = rng.normal(0, 1, (d, true_rank)) @ rng.normal(0, 1, (true_rank, d)) * 0.08
    X = rng.normal(0, 1, (n, d)); Y = X @ (W + dW).T + rng.normal(0, 0.02, (n, d))
    return W, X[:500], Y[:500], X[500:], Y[500:]

def train_full(W, X, Y, steps=400, lr=0.01):
    W, state = W.copy(), {}
    for t in range(1, steps + 1):
        G = 2 * (X @ W.T - Y) / Y.size
        adam([W], [G.T @ X], state, lr, t)
    return W
