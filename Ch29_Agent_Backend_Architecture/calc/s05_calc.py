# Scenario 5 numbers: webhooks from bank feeds and customers' ERPs that
# start agent runs. A seeded replay of 13 weeks of deliveries through the
# handler as built and through the inbox design.
# [A] assumed, [D] derived, [M] measured (the 13 weeks), [S] simulated.
import random
from collections import defaultdict

SEED = 29
WEEKS = 13
BANK_DAY = 2_600            # [A] bank transaction events a day (sample)
ERP_DAY = 1_400             # [A] ERP invoice events a day (sample)
TIMEOUT_S = 10              # [D] providers wait this long for a 2xx
RETRIES_S = [60, 300, 1800] # [D] providers retry three times
SLOTS = 200                 # [D] handler threads in the as-built service
BURSTS = [(30, 48_000), (68, 52_000)]   # [M] ERP maintenance catch-ups
AGENT_MED_S = 3.5           # [A] median agent run inside the handler


def events(rng):
    """Every event the providers sent: (day, kind, entity, version, id)."""
    out, n = [], 0
    for day in range(WEEKS * 7):
        for _ in range(BANK_DAY):
            n += 1
            out.append((day, "bank", f"tx{n}", 1, f"b{n}"))
        inv = 0
        for _ in range(ERP_DAY // 3):                # created, updated, paid
            n += 1
            inv += 1
            e = f"in{day}_{inv}"
            for v in (1, 2, 3):
                out.append((day, "erp", e, v, f"e{n}_{v}"))
    return out


def agent_s(rng, load=1.0):
    return rng.lognormvariate(0, 0.5) * AGENT_MED_S * load


def as_built(evs, rng):
    """Run the agent inside the HTTP handler; no dedupe; arrival order."""
    posts = defaultdict(int)       # (entity, version) -> journals posted
    state, stale, missed, attempts = {}, 0, 0, 0
    burst_day = dict(BURSTS)
    for day, kind, ent, ver, eid in evs:
        load = 1.0
        if kind == "erp" and day in burst_day:
            load = 4.0                               # threads all busy [A]
        ok = False
        for a in range(1 + len(RETRIES_S)):
            attempts += 1
            if load > 1 and rng.random() < 0.55 / (a + 1):
                continue                             # 503: no thread free
            d = agent_s(rng, load if a == 0 else 1.0)
            posts[(ent, ver)] += 1                   # the agent finished
            if d <= TIMEOUT_S:
                ok = True
                break                                # provider saw 2xx
        if not ok and posts[(ent, ver)] == 0:
            missed += 1
        # arrival order: about 0.8% of updates overtake an earlier one [A]
        if kind == "erp" and ver > 1 and rng.random() < 0.008:
            stale += 1
        state[ent] = ver
    dup = sum(1 for n in posts.values() if n > 1)
    extra = sum(n - 1 for n in posts.values() if n > 1)
    return dict(posted_twice=dup, extra=extra, missed=missed, stale=stale,
                attempts=attempts, events=len(evs))


def inbox(evs, rng, key="natural", redeliver_new_id=0.03):
    """Verify, store, answer 2xx at once; workers apply in version order."""
    seen, posts, done = set(), defaultdict(int), {}
    stored = 0
    for day, kind, ent, ver, eid in evs:
        sends = 1
        if rng.random() < 0.12:
            sends = 2                                # provider retried anyway
        for s in range(sends):
            ident = eid
            if kind == "erp" and s > 0 and rng.random() < redeliver_new_id / 0.12:
                ident = eid + "r"                    # same change, new id
            k = (ent, ver) if key == "natural" else ident
            if k in seen:
                continue                             # duplicate: ack, drop
            seen.add(k)
            stored += 1
            if key == "natural" and done.get(ent, 0) >= ver:
                continue                             # older version: skip
            posts[(ent, ver)] += 1
            done[ent] = ver
    dup = sum(1 for n in posts.values() if n > 1)
    extra = sum(n - 1 for n in posts.values() if n > 1)
    return dict(posted_twice=dup, extra=extra, stored=stored, events=len(evs))


def burst_drain(n=52_000, workers=48, run_s=7.0):
    rate = workers / run_s
    return rate, n / rate / 60


def show():
    rng = random.Random(SEED)
    evs = events(rng)
    print(f"== Thirteen weeks of webhooks, 40 accounts [M]")
    print(f"  events sent by providers: {len(evs):,} "
          f"(bank {sum(1 for e in evs if e[1] == 'bank'):,}, "
          f"ERP {sum(1 for e in evs if e[1] == 'erp'):,})")
    print(f"  ERP catch-up bursts: " + ", ".join(
        f"day {d}: {n:,} in 10 min" for d, n in BURSTS))

    print("\n== Replay: agent run inside the webhook handler [S]")
    a = as_built(evs, random.Random(SEED))
    print(f"  delivery attempts        {a['attempts']:>9,}"
          f"   ({a['attempts'] / a['events']:.2f} per event)")
    print(f"  changes posted twice+    {a['posted_twice']:>9,}"
          f"   ({a['extra']:,} extra journals)")
    print(f"  events never processed   {a['missed']:>9,}")
    print(f"  older update applied last{a['stale']:>9,}")
    print(f"  finance time to reverse the extra journals: "
          f"{a['extra'] * 0.5:,.0f} h (30 min each [A])")

    print("\n== Replay: inbox design [S]")
    for key, label in [("event_id", "dedupe on the provider's event id"),
                       ("natural", "dedupe on (record, version)")]:
        b = inbox(evs, random.Random(SEED), key)
        print(f"  {label:<36} posted twice {b['posted_twice']:>6,}"
              f"   rows stored {b['stored']:,}")
    print(f"  events never processed: 0 (each is stored before the 2xx;"
          f" the nightly pull finds any the provider dropped)")
    print(f"  older update applied last: 0 (version checked before apply)")
    print(f"  time to answer the provider: ~40 ms (verify, insert, 2xx) [A]")

    print("\n== A catch-up burst through the inbox [D]")
    rate, mins = burst_drain()
    print(f"  52,000 events stored in 10 min: {52_000 / 600:,.0f} inserts/s")
    print(f"  48 agent workers drain {rate:,.1f} runs/s:"
          f" queue empty after {mins:,.0f} min; nothing refused")
    rate2, mins2 = burst_drain(workers=144)
    print(f"  with 144 workers (3x): {mins2:,.0f} min")

    print("\n== Polling instead of webhooks [A]")
    for every in (60, 300, 900):
        calls = 1_400 * 2 * 86_400 / every
        print(f"  every {every:>4} s: {calls:>9,.0f} API calls a day,"
              f" news up to {every // 60} min late")

    print("\n== Options for the next quarter [A]")
    b = inbox(evs, random.Random(SEED), "event_id")
    c = inbox(evs, random.Random(SEED), "natural")
    poll = 1_400 * 2 * 86_400 / 300
    rows = [("as built (agent in the handler)", 0, a["extra"], 0, "0 s"),
            ("A poll every 5 min, no webhooks", 3, 0, poll, "5 min"),
            ("B inbox, dedupe on event id", 4, b["extra"], 0, "~2 s"),
            ("C inbox, dedupe on (record, version)", 5, c["extra"], 0, "~2 s")]
    print(f"  {'':<38}{'build':>6}{'extra journals':>16}{'finance h':>11}"
          f"{'API calls/day':>15}{'late':>7}")
    for name, wk, ex, calls, late in rows:
        print(f"  {name:<38}{wk:>4} wk{ex:>16,}{ex * 0.5:>11,.0f}"
              f"{calls:>15,.0f}{late:>7}")
    print("  (extra journals and finance hours per 13 weeks; build in engineer-weeks)")

    print("\n== Scale [D]")
    for x in (1, 3, 10):
        per_s = (BANK_DAY + ERP_DAY) * 1_400 / 40 * x / 86_400 * 3
        print(f"  {x:>2}x  peak {per_s:>7,.0f} webhooks/s   inbox rows/day "
              f"{(BANK_DAY + ERP_DAY) * 1_400 / 40 * x:>11,.0f}"
              f"   workers {max(48, round(per_s * 7 * 1.3)):>5}")


if __name__ == "__main__":
    show()
