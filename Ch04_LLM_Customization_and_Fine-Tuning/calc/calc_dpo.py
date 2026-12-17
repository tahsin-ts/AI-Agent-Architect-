# Scenario 05 worked numbers beyond dpo.py: what the unrated reply F does, the cost of the data, and compute.
# Run: python3 calc_dpo.py
import numpy as np
from dpo import train, report, REF, PAIRS
print("REPLY F (never rated): probability by beta [D]")
for b in (0.1, 0.5, 1.0, 2.0):
    p = report(train(b), b)[0]
    print(f"  beta {b:<4} P(F) {p[5]:.3f}  (SFT 0.050)   P(D, the false refund promise) {p[3]:.3f}  (SFT 0.150)")
print("\nRATER SHARE -> TARGET MARGIN beta*h = log(q/(1-q)) [D]")
for q in (0.6, 0.75, 0.9, 0.99, 1.0):
    t = "infinite (keeps pushing)" if q == 1 else f"{np.log(q / (1 - q)):.2f}"
    print(f"  q = {q:<5} target {t}")
PAIRS_N, PRICE, THUMBS = 9000, 0.40, 40000                                   # [A] pairs; $ per comparison
print(f"\nDATA [A] 9,000 pairs x ${PRICE} = ${PAIRS_N * PRICE:,.0f}; 40,000 thumbs from agents, free but unpaired")
TOK = 420                                                                   # [A] tokens per prompt+reply
for name, rows, passes in [("SFT on 6,000 chats", 6000, 1), ("DPO on 9,000 pairs", 9000, 4),
                           ("KTO on 40,000 thumbs", 40000, 2), ("RLHF with PPO, 20k samples x 4 epochs", 20000, 4 * 3)]:
    # DPO: chosen+rejected through policy and frozen reference = 4 forward passes per pair; PPO adds sampling,
    # the reward model and value head (about 3x a DPO step) [A]
    print(f"  {name:<40} forward passes {rows * passes:>8,}  tokens {rows * passes * TOK / 1e6:6.1f}M")
print("\nGPU HOURS on one 80 GB GPU at 2,500 tokens a second with LoRA [A]")
for name, toks in [("DPO, 2 epochs", 9000 * 4 * TOK * 2), ("KTO, 2 epochs", 40000 * 2 * TOK * 2),
                   ("PPO", 20000 * 12 * TOK)]:
    h = toks / 2500 / 3600
    print(f"  {name:<14} {h:5.1f} h  -> ${h * 2.5:,.0f} at $2.50 an hour [A]")
