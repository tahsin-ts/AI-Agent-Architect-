# Step 5.1 run: full fine-tune against LoRA at ranks 1-16 on one tenant's data.
import numpy as np
from lora import LoRALinear, train_lora, mse
from tenants import tenant_task, train_full

W, X, Y, Xv, Yv = tenant_task()
print(f"base model, no tuning        val MSE {mse(Xv @ W.T, Yv):.5f}   trainable {0:>5}")
Wf = train_full(W, X, Y)
print(f"full fine-tune               val MSE {mse(Xv @ Wf.T, Yv):.5f}   trainable {W.size:>5}")
for r in [1, 2, 4, 8, 16]:
    L = train_lora(W, X, Y, r, alpha=2 * r)
    print(f"LoRA r={r:<2} alpha={2 * r:<3}          val MSE {mse(L.forward(Xv), Yv):.5f}   "
          f"trainable {L.trainable():>5}  ({L.trainable() / W.size:.1%} of W)")
L = train_lora(W, X, Y, 4, alpha=8)
print(f"base weight changed by LoRA training: {not np.array_equal(L.W, W)}")
for a in (2, 8, 32):
    print(f"r=4 alpha={a:<2} (scale {a / 4:.1f})          val MSE {mse(train_lora(W, X, Y, 4, alpha=a).forward(Xv), Yv):.5f}")
