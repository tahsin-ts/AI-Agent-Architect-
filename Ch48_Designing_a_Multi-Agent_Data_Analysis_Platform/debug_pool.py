"""Scenario 03 debugging exercise (seeded simulation, all figures [S]).
Analysts say new notebooks hang on Monday mornings, but the dashboard's daily p95 start time is
fine. Replays Monday 08:00-18:00: 0.25 new sessions a second [A], plus 300 more between 09:00 and
09:02 [A]. Warm pool target 20; a cold microVM takes 2.5-3.5 s to boot [A]."""
import heapq, random

def simulate(target, max_boots, prewarm=None, seed=48):
    rng = random.Random(seed)
    t, arrivals = 8 * 3600.0, []
    while t < 18 * 3600:
        t += rng.expovariate(0.25); arrivals.append(t)
    t = 9 * 3600.0
    while t < 9 * 3600 + 120:
        t += rng.expovariate(2.5); arrivals.append(t)
    arrivals.sort()
    pool, booting, waiting, waits, log = target, [], [], [], []
    def refill(now, tgt):
        while pool + len(booting) < tgt + len(waiting) and len(booting) < max_boots:
            heapq.heappush(booting, now + rng.uniform(2.5, 3.5))
    for a in arrivals:
        tgt = target
        if prewarm and prewarm[0] <= a < prewarm[1]:
            tgt = prewarm[2]                         # scheduled pre-warm for the Monday rush
        while booting and booting[0] <= a:           # VMs that finished booting
            done = heapq.heappop(booting)
            if waiting:
                arr = waiting.pop(0); w = done - arr + 0.4
                waits.append((arr, w))
                if 9 * 3600 <= arr < 9 * 3600 + 120 and len(log) < 3 and w > 5:
                    log.append((arr, w, len(booting) + 1))
            else:
                pool += 1
            refill(done, tgt)
        if pool:
            pool -= 1; waits.append((a, 0.4))
        else:
            waiting.append(a)
        refill(a, tgt)
    while waiting:                                   # drain the queue at the end
        done = heapq.heappop(booting); arr = waiting.pop(0)
        waits.append((arr, done - arr + 0.4)); refill(done, target)
    return waits, log

def pct(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))]

def hhmm(t):
    t = int(t); return f"{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}"

def show(title, waits):
    print(title)
    allw = [w for _, w in waits]
    print(f"  whole day: {len(allw):,} starts, p50 {pct(allw, .5):.1f} s, p95 {pct(allw, .95):.1f} s")
    print("  minute   starts  p50 s  p95 s  max s")
    for m in range(8 * 60 + 58, 9 * 60 + 6):
        ws = [w for a, w in waits if m * 60 <= a < m * 60 + 60]
        print(f"  {m // 60:02d}:{m % 60:02d}  {len(ws):>8}{pct(ws, .5):>7.1f}{pct(ws, .95):>7.1f}"
              f"{max(ws):>7.1f}")

waits, log = simulate(target=20, max_boots=4)
show("== As shipped: pool target 20, at most 4 boots at once", waits)
print("  session logs:")
for arr, w, b in log:
    print(f"    {hhmm(arr)} start waited {w:.1f} s: pool empty, boots in flight {b} of 4")
waits, _ = simulate(target=20, max_boots=16, prewarm=(8 * 3600 + 55 * 60, 9 * 3600 + 5 * 60, 320))
show("== Fixed: pre-warm to 320 from 08:55 to 09:05, at most 16 boots at once", waits)
