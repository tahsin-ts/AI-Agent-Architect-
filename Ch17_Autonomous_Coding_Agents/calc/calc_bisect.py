# Scenario 05, Step 6: runner minutes and wrong reverts for the triage agent as the company grows.
# Steps = ceil(log2(commits)). Today's agent runs the full 14-minute suite once per step; the fixed
# agent runs the 1.5-minute failing module for 2 end checks, every step, 2 confirmations and 1
# revert check (as in sim_bisect.py). Growth, red nights and signatures are assumptions [A].
import math

SUITE, MODULE = 14, 1.5                       # minutes [A]
SCALE = {1: (64, 8), 3: (192, 16), 10: (640, 30)}   # commits a night, red nights a month [A]
SIGS = 1.5                                    # failing signatures per red night [A]


def right_today(n, nights=4000):
    """Share of nights today's agent blames the right commit, culprit anywhere, 20% office flake [S]
    (the same model as sens_bisect.py)."""
    import random
    import sim_bisect as sb
    sb.N = n
    orig = sb.run_tests
    rng, right = random.Random(7), 0
    for _ in range(nights):
        culprit = rng.randint(1, n)
        sb.run_tests = lambda c, r, office, k=culprit: ([sb.SIG] if c >= k else []) + (
            [("test_report_dates", "AssertionError", "date")] if r.random() < (.20 if office else .02) else [])
        right += sb.today(rng)[0] == culprit
    sb.run_tests, sb.N = orig, 64
    return right / nights


def steps(n):
    return math.ceil(math.log2(n))


def minutes(n):
    s = steps(n)
    return s * SUITE, (2 + s + 2 + 1) * MODULE


if __name__ == "__main__":
    print("one bisect [D]")
    for n in (16, 64, 256, 1024):
        t, f = minutes(n)
        print(f"   {n:>5} commits: {steps(n):>2} steps, today {t:>5.1f} min, fixed {f:>5.1f} min")
    print("a month at 1x, 3x, 10x [D]")
    print(f"   {'x':>3} {'commits':>8} {'red nights':>11} {'searches':>9} {'today h':>8} {'fixed h':>8} "
          f"{'today right':>12} {'wrong reverts today':>20}")
    for x, (n, nights) in SCALE.items():
        t, f = minutes(n)
        r = right_today(n)
        searches = nights * SIGS
        print(f"   {x:>3} {n:>8} {nights:>11} {searches:>9.0f} {nights * t / 60:>8.1f} {searches * f / 60:>8.1f} "
              f"{r:>12.1%} {nights * (1 - r):>20.1f}")
