"""Scenario 03 worked numbers: the turn budget, a seeded turn-latency simulation, capacity, cost and scaling.
Labels: [A] assumed, [D] derived by the formula shown, [S] from the seeded simulation."""
import math, random

OLD = {"silence wait": 700, "speech-to-text": 350, "language model": 600, "text-to-speech": 170, "network": 80}
NEW = {"silence wait": 250, "speech-to-text": 120, "language model": 300, "text-to-speech": 120, "network": 80}
print("1. Turn budget, p50 in ms [A]")
for k in OLD:
    print(f"   {k:16}{OLD[k]:>7}{NEW[k]:>7}")
print(f"   {'total':16}{sum(OLD.values()):>7}{sum(NEW.values()):>7}")

def lognorm(rng, p50, p95):
    s = math.log(p95 / p50) / 1.645
    return p50 * math.exp(rng.gauss(0, s))

def turns(path, n=20_000, seed=3):
    """Time from the caller's last word to the first audio the caller hears, per turn."""
    rng, plain, tool = random.Random(seed), [], []
    for _ in range(n):
        base = OLD if path == "old" else NEW
        t = sum(lognorm(rng, v, v * 1.7) for v in base.values())
        if rng.random() < 0.40:                           # [A] 40% of turns call a tool: p50 300 ms, p95 1.5 s
            d = lognorm(rng, 300, 1500)
            if path == "early start":                     # call starts on the partial transcript,
                d = max(0.0, d - 370)                     # during the silence wait and the last ASR words
            if path != "old":
                d = min(d, 700)                           # after 700 ms one short line plays: silence ends
            tool.append(t + d)
        else:
            plain.append(t)
    q = lambda xs, f: sorted(xs)[int(len(xs) * f)]
    every = plain + tool
    return [(name, q(xs, 0.5), q(xs, 0.95)) for name, xs in (("no tool", plain), ("with tool", tool),
                                                             ("all", every))]

print("2. Time to first audio over 20,000 simulated turns, 40% with a tool [S]")
for path in ("old", "new", "early start"):
    print(f"   {path} path: " + "   ".join(f"{n} p50 {a:,.0f} / p95 {b:,.0f} ms" for n, a, b in turns(path)))

CALLS, MIN, PEAK_SHARE = 5_000, 4, 0.15                  # [A]
at_once = CALLS * PEAK_SHARE * MIN / 60
print("3. Capacity [D]")
print(f"   {CALLS * PEAK_SHARE:,.0f} calls in the busiest hour x {MIN} min = {CALLS * PEAK_SHARE * MIN:,.0f} "
      f"call-minutes -> {at_once:.0f} calls at once; plan 2x = {2 * at_once:.0f} streams")

COST = {"speech-to-text": 4 * 0.006, "text-to-speech": 2 * 0.015, "language model": 12 * 0.004, "tools": 0.008}
print("4. Cost per call [A] prices")
for k, v in COST.items():
    print(f"   {k:16}${v:.3f}")
call = sum(COST.values())
print(f"   {'total':16}${call:.3f}   a day ${CALLS * call:,.0f}")

print("5. Scaling [D]")
print(f"   {'':24}{'1x':>10}{'10x':>10}{'100x':>10}")
for name, f in [("calls at once", lambda x: f"{at_once * x:,.0f}"),
                ("streams to reserve (2x)", lambda x: f"{2 * at_once * x:,.0f}"),
                ("model turns a minute", lambda x: f"{at_once * x * 3:,.0f}"),
                ("audio in, MB/s (8 kHz)", lambda x: f"{at_once * x * 16_000 / 1e6:.1f}"),
                ("cost a day", lambda x: f"${CALLS * x * call:,.0f}")]:
    print(f"   {name:24}" + "".join(f"{f(x):>10}" for x in (1, 10, 100)))

print("6. Sensitivity: budget p50 (no tool) by silence wait and first token [D]")
print("   " + f"{'silence wait':14}" + "".join(f"{f'token {t} ms':>16}" for t in (200, 300, 500)))
for wait in (150, 250, 400):
    print("   " + f"{str(wait) + ' ms':14}" + "".join(
        f"{sum(NEW.values()) - 250 - 300 + wait + t:>13,} ms" for t in (200, 300, 500)))
