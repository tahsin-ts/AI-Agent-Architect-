"""Scenario 01 debugging exercise: claim-file summaries that dropped the exclusion.

A seeded simulation of the five-week pilot of idea 6 (10 handlers, 300 summaries a week) [S].
Release 1 cuts every file at MAX_INPUT tokens before the model sees it; the claims system exports the
policy schedule, which holds the exclusions, as the LAST document of the file. The weekly quality check
reads 50 summaries chosen at random from claims CLOSED that week.
Release 2 summarises the file in parts (policy schedule first, then the rest in 10,000-token chunks)
and draws the weekly check by file length.
Run: python3 debug_summaries.py   (output saved to out/debug_summaries.txt)
"""
import math
import random

MAX_INPUT = 16_000          # [A] input cap set in release 1 to control cost
EXCL_SHARE = 0.45           # [A] share of claims where an exclusion matters to the decision


def pilot(release, seed=11):
    rng = random.Random(seed)
    rows = []
    for week in range(1, 6):
        for i in range(300):
            tokens = int(math.exp(rng.gauss(math.log(9000), 0.6)))      # file length [A]
            long_ = tokens > MAX_INPUT
            has_excl = rng.random() < EXCL_SHARE
            truncated = release == 1 and long_
            if not has_excl:
                miss = False
            elif truncated:
                miss = rng.random() < 0.85      # schedule cut off: exclusion usually missing [A]
            else:
                miss = rng.random() < 0.01      # model omits it anyway [A]
            closed = rng.random() < (0.12 if long_ else 0.70)   # long files are open, disputed claims [A]
            rows.append(dict(week=week, tokens=tokens, long=long_, truncated=truncated, has_excl=has_excl,
                             miss=miss, closed=closed, id=f"CF-{week}{i:03d}"))
    return rows


def weekly_check(rows, release, rng):
    print("weekly quality check (50 summaries read by a senior handler):")
    total = 0
    for w in range(1, 6):
        wk = [r for r in rows if r["week"] == w]
        if release == 1:
            pool = [r for r in wk if r["closed"]]
            sample = rng.sample(pool, 50)
        else:                                  # by length: 35 short, 15 long
            short = [r for r in wk if not r["long"]]
            lng = [r for r in wk if r["long"]]
            sample = rng.sample(short, 35) + rng.sample(lng, 15)
        n_long = sum(r["long"] for r in sample)
        misses = sum(r["miss"] for r in sample)
        print(f"  week {w}: checked 50, long files {n_long:2d}, missed exclusions {misses}")
        total += misses
    return total


def by_length(rows):
    buckets = [(0, 8000), (8000, 16000), (16000, 24000), (24000, 10**9)]
    print("all summaries with an exclusion that matters, by file length:")
    for lo, hi in buckets:
        s = [r for r in rows if lo <= r["tokens"] < hi and r["has_excl"]]
        m = sum(r["miss"] for r in s)
        t = sum(r["truncated"] for r in s)
        name = f"{lo//1000}k-{hi//1000}k" if hi < 10**9 else f"{lo//1000}k+"
        print(f"  {name:>8s} tokens: {len(s):4d} summaries, cut at {MAX_INPUT:,}: {t:4d}, "
              f"missed exclusion {m:3d} ({m/max(1,len(s)):.1%})")


def main():
    rng = random.Random(3)
    rows = pilot(1)
    print("== release 1, five-week pilot, 1,500 summaries [S]")
    t = weekly_check(rows, 1, rng)
    print(f"  checked 250, missed {t} ({t/250:.1%}): read at the time as 'the model sometimes forgets'")
    long_ = [r for r in rows if r["long"]]
    print(f"files over {MAX_INPUT:,} tokens: {len(long_)} of {len(rows)} ({len(long_)/len(rows):.1%}); "
          f"share of them closed in their week: {sum(r['closed'] for r in long_)/len(long_):.0%}")
    print("handler flags in week 5: 'summary says no exclusion applies' on CF-5" +
          ", CF-5".join(r["id"][4:] for r in [r for r in rows if r["week"] == 5 and r["miss"]][:3]))
    sample = [r for r in rows if r["week"] == 5 and r["miss"]][:4]
    print("trace of flagged summaries (id, input tokens, sent to model, schedule in input):")
    for r in sample:
        print(f"  {r['id']}  file {r['tokens']:6,}  sent {min(r['tokens'], MAX_INPUT):6,}  "
              f"schedule {'no' if r['truncated'] else 'yes'}")
    by_length(rows)
    tot = [r for r in rows if r["has_excl"]]
    print(f"overall: {sum(r['miss'] for r in tot)} of {len(tot)} missed ({sum(r['miss'] for r in tot)/len(tot):.1%})")
    print()

    rows2 = pilot(2)
    print("== release 2: schedule first, summarised in parts, check drawn by length [S]")
    weekly_check(rows2, 2, random.Random(3))
    by_length(rows2)
    tot = [r for r in rows2 if r["has_excl"]]
    print(f"overall: {sum(r['miss'] for r in tot)} of {len(tot)} missed ({sum(r['miss'] for r in tot)/len(tot):.1%})")


if __name__ == "__main__":
    main()
