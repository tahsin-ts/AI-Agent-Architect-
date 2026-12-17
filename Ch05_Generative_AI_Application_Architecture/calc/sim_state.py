"""Scenario 01, Step 5.7: where conversation state lives, simulated over one day.

Three designs on the same seeded day of 40,000 conversations [S]:
  prototype  state in pod memory, load balancer spreads turns over pods
  sticky     state in pod memory, sticky routing by conversation id
  external   stateless pods; Redis + Postgres; plans on a job queue
Pods follow the autoscaler (4 to 30), six rolling deploys and three crashes.
Run: python3 sim_state.py
"""
import bisect
import random
import zlib

SEED = 5
CONV = 40_000
HOURLY = [1, 1, 1, 1, 1, 2, 4, 7, 9, 10, 10, 9, 8, 9, 10, 10, 9, 8,
          7, 7, 6, 4, 2, 1]                     # relative traffic by hour [A]
DEPLOYS = [10.0, 11.5, 14.0, 15.5, 17.0, 20.0]   # rolling deploys, hour [A]
CRASHES = [9.3, 13.7, 18.2]                      # pod crashes, hour [A]
THINK = 40          # mean seconds between turns [A]
PLAN_SHARE = 0.15   # [A]
EDGE = 30           # edge timeout, seconds [A]


def pods_for(h):
    return max(4, min(30, round(30 * HOURLY[h] / max(HOURLY))))


def timeline(rng):
    """Return change times and the live pod set after each change."""
    nid = 0
    live = []
    events = []                      # (time, kind, arg)
    for h in range(24):
        events.append((h * 3600.0, "scale", pods_for(h)))
    for d in DEPLOYS:
        events.append((d * 3600, "deploy", None))
    for c in CRASHES:
        events.append((c * 3600, "crash", None))
    events.sort(key=lambda e: e[0])
    times, sets = [], []
    pending = []                     # (time, old pod) restarts of a deploy

    def snap(t):
        times.append(t)
        sets.append(tuple(live))

    for t, kind, arg in events:
        while pending and pending[0][0] <= t:
            pt, old = pending.pop(0)
            if old in live:
                live[live.index(old)] = nid
                nid += 1
                snap(pt)
        if kind == "scale":
            while len(live) < arg:
                live.append(nid)
                nid += 1
            del live[arg:]
        elif kind == "deploy":
            pending += [(t + 20 * i, p) for i, p in enumerate(live)]
            pending.sort()
        else:
            i = rng.randrange(len(live))
            live[i] = nid
            nid += 1
        snap(t)
    for pt, old in pending:
        if old in live:
            live[live.index(old)] = nid
            nid += 1
            snap(pt)
    return times, sets


def make_turns(rng):
    turns = []
    hours = rng.choices(range(24), weights=HOURLY, k=CONV)
    for c, h in enumerate(hours):
        t = h * 3600 + rng.random() * 3600
        guest = rng.random() < 0.22
        n = rng.randint(2, 10)
        for k in range(n):
            plan = rng.random() < PLAN_SHARE
            dur = max(8.0, rng.gauss(26, 4)) if plan else rng.uniform(2, 6)
            turns.append((t, c, k, plan, dur, guest))
            t += dur + rng.expovariate(1 / THINK)
    turns.sort()
    return turns


def rendezvous(conv, pods):
    return max(pods, key=lambda p: zlib.crc32(f"{conv}:{p}".encode()))


def run(design, turns, times, sets, rng):
    has = {}                       # conv -> pod holding its memory state
    lost = cut = timeouts = retried = later = 0
    hit = set()
    for t, c, k, plan, dur, guest in turns:
        live = sets[bisect.bisect_right(times, t) - 1]
        if design == "prototype":
            pod = rng.choice(live)
        elif design == "sticky":
            pod = rendezvous(c, live)
        else:
            pod = None
        if k > 0:
            later += 1
            if design != "external" and has.get(c) != pod:
                lost += 1
                hit.add(c)
        if pod is not None:
            has[c] = pod
        if plan:
            end = sets[bisect.bisect_right(times, t + dur) - 1]
            if design == "external":
                worker = rendezvous(c, live)          # worker pods restart too
                if worker not in end:
                    retried += 1
            else:
                if dur > EDGE:
                    timeouts += 1
                elif pod not in end:
                    cut += 1
    convs = len({c for _, c, *_ in turns})
    return later, lost, len(hit) / convs, timeouts, cut, retried


def main():
    rng = random.Random(SEED)
    times, sets = timeline(rng)
    turns = make_turns(rng)
    plans = sum(1 for x in turns if x[3])
    print(f"seeded day: {CONV:,} conversations, {len(turns):,} turns,"
          f" {plans:,} plans, {len(times)} pod-set changes [S]")
    print()
    print("design      later turns  lost history  convs hit  plan timeouts"
          "  plans cut  plans retried")
    for d in ("prototype", "sticky", "external"):
        later, lost, convs, to, cut, rt = run(d, turns, times, sets, random.Random(SEED))
        print(f"{d:<11} {later:>11,} {lost:>7,} {lost / later:>5.1%}"
              f" {convs:>9.1%} {to:>7,} {to / plans:>5.1%} {cut:>10,} {rt:>14,}")


if __name__ == "__main__":
    main()
