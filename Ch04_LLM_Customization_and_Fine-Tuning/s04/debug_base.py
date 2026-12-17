# 5.6: the base model was upgraded on Monday. Base evals passed;
# by Tuesday 28 tenants said their replies "lost the house style".
# A two-layer stand-in: h = relu(x W1^T), y = h W2^T, LoRA on W2.
import numpy as np
from lora import train_lora, mse

def two_layer(d=32, hidden=64, n=600, seed=11):
    rng = np.random.default_rng(seed)
    W1 = rng.normal(0, 1 / np.sqrt(d), (hidden, d))
    W2 = rng.normal(0, 1 / np.sqrt(hidden), (d, hidden))
    dW = rng.normal(0, 1, (d, 4)) @ rng.normal(0, 1, (4, hidden))
    X = rng.normal(0, 1, (n, d))
    return W1, W2, dW * 0.05, X

def hidden(X, W1):
    return np.maximum(X @ W1.T, 0)

def upgrade(W1, W2, noise=0.0, seed=12):
    """New base: same outputs, hidden units in a new order (what a
    retrain does to internal coordinates), plus optional drift."""
    rng = np.random.default_rng(seed)
    P = np.eye(W1.shape[0])[rng.permutation(W1.shape[0])]
    W1n = P @ W1 + rng.normal(0, noise, W1.shape)
    return W1n, W2 @ P.T

def style_error(W1, W2, layer, X, Y):
    H = hidden(X, W1)
    layer.W = W2
    return mse(layer.forward(H), Y)

def fit(W1, W2, X, Y, r=4):
    return train_lora(W2, hidden(X, W1), Y, r, alpha=2 * r)
