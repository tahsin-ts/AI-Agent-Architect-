# Values for the dry-run tables in the book (Steps 5.1-5.8).
import asyncio, numpy as np
from lora import LoRALinear, train_lora, mse
from tenants import tenant_task
from merge import quant4, merge
from serve import make_adapters, forward_mixed, cache_run

W, X, Y, Xv, Yv = tenant_task()
print("Q1 · one LoRA layer, r=4, alpha=8")
L = LoRALinear(W.copy(), 4, 8)
print(f"   W {W.shape}, A {L.A.shape}, B {L.B.shape}, scale {L.scale}; trainable {L.trainable()} of {W.size}")
print(f"   step 0: B all zero -> output equals base: {np.allclose(L.forward(Xv), Xv @ W.T)}; val MSE {mse(L.forward(Xv), Yv):.5f}")
for steps in (1, 10, 50, 400):
    print(f"   after {steps:>3} steps: val MSE {mse(train_lora(W, X, Y, 4, 8, steps=steps).forward(Xv), Yv):.5f}")
L4 = train_lora(W, X, Y, 4, 8)
print(f"   |B| after training {np.abs(L4.B).mean():.4f}; |s*B@A| mean {np.abs(L4.scale * L4.B @ L4.A).mean():.4f}; |W| mean {np.abs(W).mean():.4f}")
print("Q2 · merge")
print(f"   one row of W[0,:4] {np.round(W[0, :4], 4)}; merged {np.round(merge(W, L4)[0, :4], 4)}")
print(f"   quant4 W[0,:4] {np.round(quant4(W)[0, :4], 4)}; scale row0 {np.abs(W[0]).max() / 7:.4f}")
print("Q3 · a mixed batch of 6 rows")
rng = np.random.default_rng(2); D = 8; Wb = rng.normal(0, .3, (D, D)); ad = make_adapters(3, D, 2)
Xb = rng.normal(0, 1, (6, D)); ten = np.array([0, 2, 0, 1, 2, 0])
print("   tenants", ten.tolist(), "-> groups", {int(t): np.where(ten == t)[0].tolist() for t in np.unique(ten)})
print(f"   base out row0[:3] {np.round((Xb @ Wb.T)[0, :3], 4)}; with adapter {np.round(forward_mixed(Xb, ten, Wb, ad)[0, :3], 4)}")
print("   cache, 4 slots, first 12 requests:")
from collections import OrderedDict
from serve import zipf
c, seq = OrderedDict(), np.random.default_rng(6).choice(40, 12, p=zipf(40))
for t in seq:
    hit = t in c
    if hit: c.move_to_end(t)
    else:
        c[t] = 1
        if len(c) > 4: ev = c.popitem(last=False)[0]
    print(f"     T{t:02d} {'hit ' if hit else 'load'} cache {[f'T{k:02d}' for k in c]}")
