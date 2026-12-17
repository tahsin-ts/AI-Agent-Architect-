# A tiny CPU stand-in for the fine-tuned router: bag of words and word pairs into a softmax layer.
# It is not an LLM. The point of the scenario is what the data does to any model trained on it.
import re
import numpy as np
from data import TOOLS

def feats(text):
    w = re.sub(r"kf\d+", "kf#", text.lower())
    w = re.findall(r"[a-z#]+", w)
    return w + [a + "_" + b for a, b in zip(w, w[1:])]

class Router:
    def fit(self, rows, epochs=60, lr=0.5, l2=1e-4):
        vocab = sorted({f for r in rows for f in feats(r["text"])})
        self.ix = {f: i for i, f in enumerate(vocab)}
        X, y = self._x(rows), np.array([TOOLS.index(r["tool"]) for r in rows])
        self.W = np.zeros((X.shape[1], len(TOOLS)))
        Y = np.eye(len(TOOLS))[y]
        for _ in range(epochs):                       # full-batch gradient descent on cross-entropy
            p = self._softmax(X @ self.W)
            self.W -= lr * (X.T @ (p - Y) / len(rows) + l2 * self.W)
        return self

    def _x(self, rows):
        X = np.zeros((len(rows), len(self.ix)))
        for i, r in enumerate(rows):
            for f in feats(r["text"]):
                if f in self.ix: X[i, self.ix[f]] = 1.0
        return X

    @staticmethod
    def _softmax(z):
        e = np.exp(z - z.max(1, keepdims=True)); return e / e.sum(1, keepdims=True)

    def proba(self, rows):
        return self._softmax(self._x(rows) @ self.W)

    def accuracy(self, rows, key="tool"):
        pred = self.proba(rows).argmax(1)
        return float(np.mean([TOOLS[p] == r[key] for p, r in zip(pred, rows)]))
