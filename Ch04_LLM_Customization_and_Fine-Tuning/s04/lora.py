# Q1: LoRA on one linear layer, in NumPy. The base weight W stays
# frozen; only the low-rank pair A (r x d_in), B (d_out x r) trains.
# A CPU stand-in for one projection inside a transformer.
import numpy as np

class LoRALinear:
    def __init__(self, W, r, alpha, seed=0):
        rng = np.random.default_rng(seed)
        self.W = W                        # frozen, d_out x d_in
        self.A = rng.normal(0, 1 / np.sqrt(W.shape[1]),
                            (r, W.shape[1]))
        self.B = np.zeros((W.shape[0], r))   # starts at the base
        self.scale = alpha / r

    def forward(self, X):                 # x W^T + s x A^T B^T
        self.X, self.H = X, X @ self.A.T
        return X @ self.W.T + self.scale * self.H @ self.B.T

    def backward(self, G):                # grads for A, B only
        dB = self.scale * G.T @ self.H
        dA = self.scale * (G @ self.B).T @ self.X
        return dA, dB

    def trainable(self):
        return self.A.size + self.B.size

    def merged(self):
        return self.W + self.scale * self.B @ self.A

def adam(params, grads, state, lr, t, b1=0.9, b2=0.999):
    for i, (p, g) in enumerate(zip(params, grads)):
        m, v = state.get(i, (0 * p, 0 * p))
        m = b1 * m + (1 - b1) * g
        v = b2 * v + (1 - b2) * g * g
        state[i] = (m, v)
        p -= lr * (m / (1 - b1 ** t)) / \
            (np.sqrt(v / (1 - b2 ** t)) + 1e-8)

def train_lora(W, X, Y, r, alpha, steps=400, lr=0.01, seed=0):
    layer, state = LoRALinear(W.copy(), r, alpha, seed), {}
    for t in range(1, steps + 1):
        G = 2 * (layer.forward(X) - Y) / Y.size
        adam([layer.A, layer.B], layer.backward(G), state, lr, t)
    return layer

def mse(P, Y):
    return float(np.mean((P - Y) ** 2))
