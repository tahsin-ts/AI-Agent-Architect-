"""Scenario 06, Step 5.6: the rollback that did not roll back.

Release 2.0 of the extraction worker resolves fare-rules@prod once at start-up
and keeps the bundle in memory. At 10:05 the canary's auto-rollback moves the
alias from v15 back to v14, but running workers keep using v15 until they
restart. Release 2.1 re-reads the alias every 30 s and on the change event.
One seeded morning [S]. Run: python3 debug_alias.py
"""
import random

SEED = 62
WORKERS = 8
RATE = 20_000 / 86_400        # documents a second [A]
BAD = 0.18                    # v15 breaks 18% of documents [A]
ROLLBACK = 10 * 3600 + 5 * 60
END = 16 * 3600
TTL = 30


def restarts(rng):
    """Each worker restarts at a random time (autoscaler, node moves) [A]."""
    return [ROLLBACK + rng.expovariate(1 / (4 * 3600)) for _ in range(WORKERS)]


def run(release, rng):
    restart = restarts(rng)
    t = ROLLBACK - 3600
    bad = by15 = 0
    first15 = None
    log = []
    while t < END:
        t += rng.expovariate(RATE)
        w = rng.randrange(WORKERS)
        alias = "v15" if t < ROLLBACK else "v14"
        if release == "2.0":
            used = "v15" if t < restart[w] else alias
        else:
            used = alias if t >= ROLLBACK + rng.random() * TTL else "v15"
        if t >= ROLLBACK and used == "v15":
            by15 += 1
            bad += rng.random() < BAD
            if len(log) < 3 and t > ROLLBACK + 1800:
                h, m = int(t // 3600), int(t % 3600 // 60)
                log.append(f"{h:02d}:{m:02d} worker-{w} alias=v14 bundle_used=v15")
    last = max(restart) if release == "2.0" else ROLLBACK + TTL
    return by15, bad, last, log


def main():
    for rel in ("2.0", "2.1"):
        by15, bad, last, log = run(rel, random.Random(SEED))
        h, m, s = int(last // 3600), int(last % 3600 // 60), int(last % 60)
        until = "still running at 16:00" if last > END else f"until {h:02d}:{m:02d}:{s:02d}"
        print(f"== release {rel}")
        print(f"documents on v15 after the 10:05 rollback: {by15:,};"
              f" bad change fee in {bad:,}; a worker on v15 {until}")
        for line in log:
            print("  " + line)
        print()


if __name__ == "__main__":
    main()
