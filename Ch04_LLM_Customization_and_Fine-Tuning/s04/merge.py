# Q2: two ways to serve an adapter, and the QLoRA trap. Merging
# folds s*B@A into W (no extra cost per request, one copy per
# tenant). An adapter trained on a 4-bit base belongs to that base.
import numpy as np
from lora import mse

def quant4(W):
    """Symmetric 4-bit absmax per row (a stand-in for NF4)."""
    s = np.abs(W).max(1, keepdims=True) / 7
    return np.clip(np.round(W / s), -8, 7) * s

def merge(W, layer):
    return W + layer.scale * layer.B @ layer.A

def unmerge(Wm, layer):
    return Wm - layer.scale * layer.B @ layer.A

def qlora_options(W, layer_q, Xv, Yv):
    """layer_q was trained on quant4(W). Score the three ways a
    team might ship it."""
    d = layer_q.scale * layer_q.B @ layer_q.A
    return {
        "on its 4-bit base, as trained":
            mse(layer_q.forward(Xv), Yv),
        "merged, then re-quantised":
            mse(Xv @ quant4(quant4(W) + d).T, Yv),
        "added to the full-precision W":
            mse(Xv @ (W + d).T, Yv),
    }
