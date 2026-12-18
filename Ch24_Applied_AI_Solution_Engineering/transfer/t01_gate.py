"""Lab 01: referral triage. Gate each class on a fair eval set."""
import math, random

def wilson_low(ok, n, z=1.96):
    if n == 0:
        return 0.0
    p = ok / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - r) / d

# letters a week per class and how often the mock model is right [A]
MIX = {"routine": (900, 0.985), "urgent": (260, 0.93),
       "two-week-wait": (140, 0.88), "unclear": (100, 0.55)}
BAR = 0.96          # auto-file only if the low bound clears this

SIZE = {"routine": 400, "urgent": 120, "two-week-wait": 120,
        "unclear": 120}

def eval_set(seed=7):
    rng = random.Random(seed)
    rows = []
    for cls, (_, acc) in MIX.items():
        for _ in range(SIZE[cls]):
            rows.append((cls, rng.random() < acc))
    return rows

def demo(seed=7):          # 40 letters picked by the vendor
    rng = random.Random(seed)
    return [("routine", rng.random() < 0.985) for _ in range(40)]

def gate(rows):
    out = {}
    for cls in MIX:
        hits = [ok for c, ok in rows if c == cls]
        low = wilson_low(sum(hits), len(hits))
        out[cls] = ("auto-file" if low >= BAR else "person",
                    sum(hits) / len(hits), low)
    return out

d = demo()
print(f"demo: {sum(ok for _, ok in d)}/{len(d)} right "
      f"({sum(ok for _, ok in d) / len(d):.0%}), routine only")
rows = eval_set()
wk = sum(n for n, _ in MIX.values())
right = sum(n * a for n, a in MIX.values())
print(f"weekly mix accuracy: {right / wk:.1%} of {wk} letters")
auto = 0
for cls, (act, acc, low) in gate(rows).items():
    n = MIX[cls][0]
    auto += n if act == "auto-file" else 0
    print(f"{cls:14} acc {acc:.1%} low {low:.3f} -> {act}")
print(f"auto-filed {auto}/{wk} a week; urgent letters reach a person")
