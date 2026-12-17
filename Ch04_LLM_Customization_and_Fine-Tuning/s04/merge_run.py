# Step 5.2 run: merge and unmerge, then the QLoRA options.
import numpy as np
from lora import train_lora, mse
from tenants import tenant_task
from merge import quant4, merge, unmerge, qlora_options

W, X, Y, Xv, Yv = tenant_task()
L = train_lora(W, X, Y, r=4, alpha=8); Wm = merge(W, L)
print(f"adapter kept separate   val MSE {mse(L.forward(Xv), Yv):.5f}")
print(f"merged into W           val MSE {mse(Xv @ Wm.T, Yv):.5f}")
print(f"max |separate - merged| {np.abs(L.forward(Xv) - Xv @ Wm.T).max():.1e}  (float rounding only)")
print(f"unmerge recovers W:     {np.allclose(unmerge(Wm, L), W)}")
Lq = train_lora(quant4(W), X, Y, r=4, alpha=8)
print("QLoRA adapter (trained on the 4-bit base):")
for k, v in qlora_options(W, Lq, Xv, Yv).items(): print(f"   {k:<34} val MSE {v:.5f}")
print(f"   {'LoRA trained on full-precision W':<34} val MSE {mse(L.forward(Xv), Yv):.5f}")
print(f"4-bit base alone, no adapter        val MSE {mse(Xv @ quant4(W).T, Yv):.5f}")
print(f"levels per row after quant4: {max(len(np.unique(r)) for r in quant4(W))}")
