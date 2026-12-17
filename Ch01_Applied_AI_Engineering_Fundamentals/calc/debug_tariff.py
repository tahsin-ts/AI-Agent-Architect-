"""Scenario 06 debugging exercise: drafts that quoted last month's tariff.

A seeded simulation of the first week of a tariff change during the 50% stage (110 agents, 4,500 emails a day) [S].
Release 1 cached each knowledge article for 7 days (TTL) to keep lookups fast. Prices changed on the 1st;
each cached article kept the old price until its own 7 days ran out, so stale drafts fell away slowly.
The eval set was frozen before the change, so it passed. Release 2 drops the cached copy when an article is
published (a publish event), checks the article version on every tariff answer, and alerts on zero-edit
sends of drafts that quote a price.
Run: python3 debug_tariff.py   (output saved to out/debug_tariff.txt)
"""
import random

EMAILS = 4500            # [A] 50% stage, emails a day
TARIFF = 0.14            # [A] share of emails whose draft quotes a price
CAUGHT = 0.62            # [A] share of wrong-price drafts the agent edits before sending
TTL = 7                  # days a cached article lives in release 1


def week(release, seed=6):
    rng = random.Random(seed)
    # each of 40 tariff articles was cached at a random moment in the 7 days before the change
    cached_at = [rng.uniform(-TTL, 0) for _ in range(40)]
    days = []
    for day in range(1, 9):
        rows = []
        for _ in range(EMAILS):
            if rng.random() > TARIFF:
                continue
            art = rng.randrange(40)
            t = day - 1 + rng.random()                      # time since the change, in days
            if release == 1:
                stale = cached_at[art] + TTL > t           # old copy still alive
            else:
                stale = t < 2 / (24 * 60)                  # publish event clears the cache within 2 minutes
            sent_unedited = stale and rng.random() > CAUGHT
            rows.append(dict(stale=stale, sent=sent_unedited))
        days.append(rows)
    return days


def show(days):
    print("  day  price drafts  quoting old price   sent unedited   complaints (next 3 days, 40%)")
    tot = [0, 0, 0]
    for d, rows in enumerate(days, 1):
        s = sum(r["stale"] for r in rows)
        u = sum(r["sent"] for r in rows)
        tot[0] += len(rows); tot[1] += s; tot[2] += u
        print(f"  {d:3d}  {len(rows):12,d}  {s:5d} ({s/len(rows):5.1%})     {u:5d}          {round(u*0.4):5d}")
    print(f"  all  {tot[0]:12,d}  {tot[1]:5d} ({tot[1]/tot[0]:5.1%})     {tot[2]:5d}          "
          f"{round(tot[2]*0.4):5d}")
    return tot


def main():
    print("== release 1: knowledge cache, 7-day TTL, no version check [S]")
    print("eval set: 300 emails frozen on the 24th of last month; passed 97% on the 3rd (it holds old prices too)")
    print("gate dashboard on day 3: edit rate 31% (target <40%), handle time 5.6 min: all green")
    t1 = show(week(1))
    print(f"share of stale drafts sent without an edit: {t1[2]/t1[1]:.0%}")
    print("trace, email 41,207 (day 2): article TAR-12 cached day -1 at 14:10, version 7; "
          "live version 8 published day 0 at 23:55; draft quoted 27.4p/kWh, live price 24.9p")
    print()
    print("== release 2: cache cleared on publish event, version check on price answers [S]")
    t2 = show(week(2))
    print("eval set refreshed from the live knowledge base each night; zero-edit price drafts sampled 20 a day")


if __name__ == "__main__":
    main()
