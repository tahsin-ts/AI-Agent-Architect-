"""Scenario 05, Step 5.6: two AI notes on one case.

The enrichment consumer reads case.created from the CRM event bus (at-least-once
delivery). Release 1.1 dedups with an in-memory set per pod and commits offsets
every 30 s. A deploy restarts each pod with an empty set, and the bus replays
everything since the pod's last commit, so a second note is written. Release 1.2 writes the note and the event
id in one transaction (unique key) and commits the offset after the write.
One seeded day [S]. Run: python3 debug_events.py
"""
import random

SEED = 51
EVENTS = 9_000
PODS = 3
PARTS = 12
COMMIT_S = 30              # release 1.1 offset commit interval [A]
DEPLOYS = [11.0, 15.0]     # rolling deploys, hour [A]
REDELIVER = 0.003          # bus redelivers after a slow ack [A]


def make_events(rng):
    ev = []
    for i in range(EVENTS):
        t = 8 * 3600 + rng.random() * 12 * 3600
        ev.append((t, f"evt-{i:05d}", f"case-{i:05d}", rng.randrange(PARTS)))
    ev.sort()
    return ev


def deliveries(ev, rng):
    """At-least-once stream: originals, redeliveries, and replays after deploys."""
    out = [(t, e, c, p, "first") for t, e, c, p in ev]
    for t, e, c, p in ev:
        if rng.random() < REDELIVER:
            out.append((t + 35, e, c, p, "redelivered"))
    for d in DEPLOYS:
        for k in range(PODS):           # each pod restarts, its partitions move
            at = d * 3600 + 60 * k
            mine = {p for p in range(PARTS) if p % PODS == k}
            for t, e, c, p in ev:
                if p in mine and at - COMMIT_S < t <= at:
                    out.append((at + 5, e, c, p, "replayed"))
    out.sort()
    return out


def owner(p):
    return p % PODS


RESTARTS = sorted((d * 3600 + 60 * k, k) for d in DEPLOYS for k in range(PODS))


def run(stream, release):
    seen = {k: set() for k in range(PODS)}    # 1.1: memory per pod
    done = set()                              # 1.2: unique key in the DB
    notes, log = {}, []
    todo = list(RESTARTS)
    for t, e, c, p, why in stream:
        while todo and todo[0][0] <= t:
            seen[todo.pop(0)[1]] = set()      # a restarted pod forgets
        pod = owner(p)
        if release == "1.1":
            if e in seen[pod]:
                continue
            seen[pod].add(e)
        else:
            if e in done:
                continue
            done.add(e)
        notes[c] = notes.get(c, 0) + 1
        if notes[c] > 1 and len(log) < 4:
            h, m, s = int(t // 3600), int(t % 3600 // 60), int(t % 60)
            log.append(f"{h:02d}:{m:02d}:{s:02d} pod-{pod} {e} {c} {why}:"
                       f" note #{notes[c]} written")
    dup = sum(1 for v in notes.values() if v > 1)
    return dup, sum(notes.values()), log


def main():
    rng = random.Random(SEED)
    ev = make_events(rng)
    stream = deliveries(ev, rng)
    kinds = {k: sum(1 for x in stream if x[4] == k) for k in ("first", "redelivered", "replayed")}
    print(f"{EVENTS:,} case.created events; deliveries {len(stream):,}: {kinds} [S]")
    for rel in ("1.1", "1.2"):
        dup, total, log = run(stream, rel)
        print()
        print(f"== release {rel}")
        print(f"AI notes written {total:,}; cases with two or more notes {dup}")
        for line in log:
            print("  " + line)


if __name__ == "__main__":
    main()
