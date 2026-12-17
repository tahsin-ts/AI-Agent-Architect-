"""Scenario 03, 4.5 debugging exercise: the LangGraph rebuild still
loses runs. Seeded replay of a 30-day pilot month: 140 customs runs,
each waiting for a broker; the worker pod restarts twice (a deploy and
a node upgrade). A run whose state lives in the worker's memory is lost
if a restart falls inside its wait. Run: python3 debug_memorysaver.py
"""
import math, random

RESTARTS = [11.4, 23.9]          # day of month [A]


def pilot(seed=17, n=140):
    rnd = random.Random(seed)
    runs = []
    for i in range(n):
        start = rnd.uniform(0, 28)
        wait = min(5.0, math.exp(rnd.gauss(math.log(0.8), 0.6)))
        runs.append((f"cus-{i:03d}", start, wait))
    return runs


def lost(runs, store):
    if store == "postgres": return []
    return [(r, s, w) for r, s, w in runs
            if any(s < t < s + w for t in RESTARTS)]


if __name__ == "__main__":
    runs = pilot()
    waits = sorted(w for _, _, w in runs)
    print(f"pilot: {len(runs)} runs, broker wait median "
          f"{waits[len(waits) // 2]:.1f} days, longest {waits[-1]:.1f}; "
          f"restarts on days {RESTARTS}")
    for name, store in [("A. CrewAI crew, state in memory", "memory"),
                        ("B. LangGraph + MemorySaver (quickstart)", "memory"),
                        ("B. LangGraph + PostgresSaver", "postgres")]:
        L = lost(runs, store)
        print(f"   {name:<42} lost {len(L):>3} of {len(runs)}")
    L = lost(runs, "memory")
    print("   log after the day-11 restart (B with MemorySaver):")
    for r, s, w in [x for x in L if x[1] < 11.4][:3]:
        print(f"     resume {r}: no checkpoint for thread_id={r} "
              f"(started day {s:.1f}, waiting {w:.1f} days)")
