# Step 8 scaling: 40 tenants today, 400 and 4,000. [A] assumed, [M] measured here, [D] derived.
import math
from memory import lora_params, all7
P_GB, ADAPTER_MB = 16, lora_params(16, all7) * 2 / 1e6      # [D] bf16 base; r=16 all 7 projections
GPU_MEM_FREE_GB = 30                                         # [A] left for adapters after base + KV cache
PER_GPU, LOSS, GPU_H, H = 40, 0.15, 2.50, 730                # [A] as compare_designs.py
RPS_PER_TENANT = 10                                          # [A] average peak requests a second per tenant
TRAIN_GPU_H = 0.5                                            # [A] GPU hours to train one r=16 adapter
print(f"adapter size {ADAPTER_MB:.0f} MB [D]")
print(f"{'tenants':>8}{'adapters GB':>13}{'fit on 1 GPU':>14}{'pool GPUs':>11}{'$ a month':>11}"
      f"{'merged GPUs':>13}{'retrain all $':>15}")
for t in (40, 400, 4000):
    gb = t * ADAPTER_MB / 1000
    pool = math.ceil(t * RPS_PER_TENANT / (PER_GPU * (1 - LOSS))) + 1
    merged = sum(max(2, math.ceil(RPS_PER_TENANT / PER_GPU)) for _ in range(t))
    print(f"{t:>8}{gb:>13.1f}{'yes' if gb <= GPU_MEM_FREE_GB else 'no, tier':>14}{pool:>11}"
          f"{pool * GPU_H * H:>11,.0f}{merged:>13}{t * TRAIN_GPU_H * GPU_H:>15,.0f}")
print("a base upgrade means retraining every adapter: the last column is the bill for one upgrade [D]")
for s in (8, 16, 64):
    mb = lora_params(s, all7) * 2 / 1e6
    print(f"rank {s:>2}: {mb:>5.0f} MB each; 4,000 tenants {4000 * mb / 1000:>7.0f} GB")
