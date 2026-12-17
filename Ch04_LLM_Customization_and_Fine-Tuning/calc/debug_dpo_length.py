# Scenario 05, Step 4.5 debugging exercise: after DPO, replies get longer and the false refund promise grows.
# Toy policy: the six reply types of dpo.py, each in a short and a long version (12 replies).
# Run: python3 debug_dpo_length.py
import numpy as np
NAMES = ["A cites policy, label", "B cites policy", "C vague apology", "D false refund promise",
         "E asks order again", "F escalates"]
P0 = np.array([0.20, 0.15, 0.25, 0.15, 0.20, 0.05])
REF = np.log(np.concatenate([P0 * 0.6, P0 * 0.4]))       # 0..5 short (60 tokens), 6..11 long (180 tokens)
LEN = np.array([60] * 6 + [180] * 6)
def logp(t): return t - np.log(np.exp(t).sum())
def sig(x): return 1 / (1 + np.exp(-x))
# Pairs as raters saw them. Raters preferred the longer reply in mismatched pairs, even long D over short B. [A]
BUGGY = [(0, 2, .80), (6, 0, .70), (9, 1, .65), (7, 2, .80), (10, 4, .60), (9, 4, .70), (9, 3, .70), (8, 2, .60),
         (1, 3, .85), (7, 1, .70)]
FIXED = [(0, 2, .80), (0, 3, .90), (1, 3, .85), (1, 4, .60), (6, 8, .80), (6, 9, .90), (7, 9, .85), (7, 10, .60)]
def train(pairs, beta=0.5, steps=20000, lr=0.5):
    th = REF.copy()
    for _ in range(steps):
        lp = logp(th); g = np.zeros(12)
        for c, r, q in pairs:
            h = (lp[c] - REF[c]) - (lp[r] - REF[r])
            coef = -beta * (q - sig(beta * h)); g[c] += coef; g[r] -= coef
        th -= lr * g / len(pairs)
    return np.exp(logp(th))
def show(name, p):
    long_share = p[6:].sum(); ml = float((p * LEN).sum()); d = p[3] + p[9]
    print(f"  {name:<22} long {long_share:5.1%}  mean length {ml:4.0f}  false promise {d:5.1%}"
          f" (long form {p[9]:4.1%})  short correct B {p[1]:4.1%}")
print("POLICY BEFORE AND AFTER DPO (beta 0.5)")
show("SFT reference", np.exp(REF))
show("DPO, rater pairs", train(BUGGY))
show("DPO, length-matched", train(FIXED))
print("\nPAIR AUDIT")
for name, pr in [("rater pairs", BUGGY), ("length-matched", FIXED)]:
    mism = [(c, r) for c, r, _ in pr if LEN[c] != LEN[r]]
    longer = sum(LEN[c] > LEN[r] for c, r in mism)
    print(f"  {name:<15} pairs {len(pr)}, length-mismatched {len(mism)}, chosen is the longer one in {longer}")
print("\nGATE on a new pair set: fail if chosen is longer in over 60% of mismatched pairs, "
      "or if the eval's mean length rises over 20%")
