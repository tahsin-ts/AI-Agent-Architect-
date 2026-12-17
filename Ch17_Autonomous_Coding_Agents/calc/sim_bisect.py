# Scenario 05: the triage agent's bisect, replayed. 64 commits since the last green night; commit
# 41 breaks test_refund; test_report_dates is flaky (fails 20% of runs on an office-time runner, 2%
# on a UTC runner) [A]. Three agent versions: today's (any failing test = bad, one run, any runner),
# repeats only, and the fix (failure signature, pinned runner, confirmation). Runner minutes use a
# 14-minute full suite and a 1.5-minute failing module [A].
import random

CULPRIT, N, SIG = 41, 64, ("test_refund", "AssertionError", "expected 19.99, got 19.98")


def run_tests(commit, rng, office_tz):
    """Failures of one run at a commit: (test, error, message)."""
    fails = []
    if commit >= CULPRIT:
        fails.append(SIG)
    if rng.random() < (.20 if office_tz else .02):
        fails.append(("test_report_dates", "AssertionError", "expected 2026-12-14, got 2026-12-15"))
    return fails


def bisect(is_bad, lo=0, hi=None):
    """lo is known good, hi known bad; returns (culprit, steps)."""
    hi, steps = (N if hi is None else hi), []
    while hi - lo > 1:
        mid = (lo + hi) // 2
        bad = is_bad(mid)
        steps.append((mid, bad))
        lo, hi = (lo, mid) if bad else (mid, hi)
    return hi, steps


def today(rng, office=lambda: None):
    runs = []
    def is_bad(c):
        tz = office() if office() is not None else rng.random() < .5   # whichever runner is free
        runs.append(14)
        return bool(run_tests(c, rng, tz))
    return bisect(is_bad) + (sum(runs),)


def repeats(rng, k=3):
    runs = []
    def is_bad(c):
        res = []
        for _ in range(k):
            runs.append(14)
            res.append(bool(run_tests(c, rng, rng.random() < .5)))
            if not res[-1]:
                return False                           # one clean run: good
        return True                                    # all k runs failed
    return bisect(is_bad) + (sum(runs),)


def fixed(rng):
    runs = []
    def sig_at(c):
        runs.append(1.5)                               # failing module only, pinned UTC runner
        return SIG in run_tests(c, rng, False)
    if not sig_at(N) or sig_at(0):
        return None, [], sum(runs)                     # not reproducible: stop and report
    culprit, steps = bisect(sig_at)
    ok = (not sig_at(culprit - 1)) and sig_at(culprit)  # confirm before blaming
    return (culprit if ok else None), steps, sum(runs) + 1.5   # + the revert check run


if __name__ == "__main__":
    # The incident: step 1 at commit 32 ran on an office-time runner near midnight and the date test failed.
    class Night(random.Random):
        def __init__(self):
            super().__init__(0); self.n = 0
        def random(self):
            self.n += 1
            return 0.05 if self.n == 1 else 0.99     # draw 1 = the flake check of step 1
    c, steps, mins = today(Night(), office=lambda: True)
    print("== the incident, replayed (today's agent)")
    for i, (m, bad) in enumerate(steps, 1):
        print(f"   step {i}: commit {m:>2} -> {'BAD' if bad else 'good'}")
    print(f"   blamed commit {c}; runner time {mins} min")
    c, steps, mins = fixed(random.Random(1))
    print("== the fixed agent on the same history")
    for i, (m, bad) in enumerate(steps, 1):
        print(f"   step {i}: commit {m:>2} -> {'BAD' if bad else 'good'}")
    print(f"   blamed commit {c}; runner time {mins} min (incl. end checks and confirmation)")
    print("== 10,000 seeded nights per version")
    for name, fn in (("today: any failure, 1 run, any runner", today),
                     ("repeats: any failure, 3 runs must all fail", repeats),
                     ("fix: signature, pinned runner, confirm", fixed)):
        rng = random.Random(2026)
        res = [fn(rng) for _ in range(10_000)]
        right = sum(r[0] == CULPRIT for r in res) / len(res)
        wrong = sum(r[0] not in (CULPRIT, None) for r in res) / len(res)
        print(f"   {name:44} right {right:.1%}, wrong commit {wrong:.1%}, "
              f"runner min {sum(r[2] for r in res) / len(res):.1f}")
    p = .2 * .5 + .02 * .5
    print(f"worked: flake chance per run on a random runner = 0.5 x 20% + 0.5 x 2% = {p:.0%}; "
          f"two good steps -> right {(1 - p) ** 2:.1%}; with 3 runs -> {(1 - p ** 3) ** 2:.2%}")
