# DPO and IPO on a toy policy: one prompt, six possible replies, a softmax over six logits.
# Small enough to train exactly in NumPy; it shows what the losses do, not how big models behave.
import numpy as np

REPLIES = ["A cites the policy, offers the label", "B cites the policy, short", "C vague apology",
           "D promises a refund it can't give", "E asks for the order number again", "F escalates politely"]
REF = np.log(np.array([0.20, 0.15, 0.25, 0.15, 0.20, 0.05]))     # the SFT model = reference policy
# (first, second, share of raters who preferred first); raters disagree, as real raters do. F is never rated.
PAIRS = [(0, 2, 0.80), (0, 3, 0.90), (1, 2, 0.70), (1, 4, 0.60), (0, 4, 0.75), (1, 3, 0.85)]

def logp(theta): return theta - np.log(np.exp(theta).sum())
def sig(x): return 1 / (1 + np.exp(-x))

def train(beta, loss="dpo", steps=20000, lr=0.5, pairs=PAIRS):
    theta = REF.copy()
    for _ in range(steps):
        lp = logp(theta); g = np.zeros(6)
        for c, r, q in pairs:
            h = (lp[c] - REF[c]) - (lp[r] - REF[r])           # log-ratio margin
            if loss == "dpo":                                  # d/dh of -[q log s(bh) + (1-q) log s(-bh)]
                coef = -beta * (q - sig(beta * h))
            else:                                              # IPO: d/dh of (h - 1/(2 beta))^2
                coef = 2 * (h - 1 / (2 * beta))
            e = np.zeros(6); e[c] += 1; e[r] -= 1              # dh/dtheta (softmax terms cancel)
            g += coef * e
        theta -= lr * g / len(pairs)
    return theta

def report(theta, beta):
    lp = logp(theta); p = np.exp(lp); pr = np.exp(REF)
    kl = float(np.sum(p * (lp - REF)))
    margin = np.mean([(lp[c] - REF[c]) - (lp[r] - REF[r]) for c, r, _ in PAIRS])
    return p, kl, margin, beta * (lp - REF)

if __name__ == "__main__":
    print("reference (SFT) policy:", " ".join(f"{r[0]} {q:.2f}" for r, q in zip(REPLIES, np.exp(REF))))
    print("\nDPO, trained to convergence    P(A)  P(B)  P(C)  P(D)  P(E)  P(F)   KL to ref  mean margin")
    for beta in [0.1, 0.5, 1.0, 2.0]:
        p, kl, m, _ = report(train(beta), beta)
        probs = "  ".join(f"{x:.2f}" for x in p)
        print(f"  beta = {beta:<5}                 {probs}   {kl:8.2f}  {m:9.2f}")
    p, kl, m, rew = report(train(1.0), 1.0)
    print("\nimplicit reward beta*log(pi/ref), beta 1.0:",
          " ".join(f"{r[0]} {x:+.2f}" for r, x in zip(REPLIES, rew)))
    print("\nevery rater agrees (q = 1.0): mean margin as training goes on, beta 0.5")
    print("   steps      DPO      IPO   (IPO target 1/(2 beta) = 1.0)")
    sure = [(c, r, 1.0) for c, r, _ in PAIRS]
    for s in [100, 1000, 10000, 50000]:
        md = report(train(0.5, "dpo", s, pairs=sure), 0.5)[2]
        mi = report(train(0.5, "ipo", s, lr=0.05, pairs=sure), 0.5)[2]
        print(f"  {s:>6}  {md:7.2f}  {mi:7.2f}")
