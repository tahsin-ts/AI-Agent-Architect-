"""Scenario 01 worked numbers: a seeded simulation [S] of 120 research
questions, run by today's loop with three step caps and by the
planned design. Rates and prices are assumptions [A]."""
import random

SEARCH_USD = 0.005          # [A] per search call
USD_IN, USD_OUT = 3e-6, 15e-6   # [A] per token
OUT_TOK = 300               # [A] output tokens per model call
LOOP_BASE, LOOP_GROW = 1_500, 600   # [A] loop prompt: base + per step
STEP_S = 15                 # [A] seconds per loop step
ROUND_S = 90                # [A] seconds per planned round
NOTICE = 0.90               # [A] loop keeps a part in mind
REPEAT_AFTER = 60           # [A] loop starts repeating itself

def question(rng):
    parts = []
    for _ in range(rng.choice([3, 3, 4, 4, 5])):
        q = rng.choice([0.5, 0.4, 0.3, 0.2])  # P(new claim)/search
        if rng.random() < 0.08:
            q = 0.0                     # not findable: a real gap
        parts.append({"q": q, "need": rng.choice([2, 2, 3])})
    return parts

def loop(parts, cap, rng):
    seen = [i for i in range(len(parts)) if rng.random() < NOTICE]
    have = [0] * len(parts)
    searches = dups = steps = tokens = 0
    while steps < cap:
        steps += 1
        tokens += LOOP_BASE + LOOP_GROW * min(steps, 200)
        if rng.random() < 0.3:            # a thinking-only step
            continue
        searches += 1
        if steps > REPEAT_AFTER and rng.random() < min(
                0.7, (steps - REPEAT_AFTER) / 100):
            dups += 1                     # repeats an old query
            continue
        open_ = [i for i, p in enumerate(parts)
                 if i in seen and have[i] < p["need"]]
        if not open_ and rng.random() < 0.15:
            break                         # "feels done"
        if not seen:
            continue
        i = rng.choice(open_ or seen)
        if rng.random() < parts[i]["q"]:
            have[i] += 1
    answered = sum(h >= p["need"] for h, p in zip(have, parts))
    usd = (searches * SEARCH_USD + tokens * USD_IN
           + steps * OUT_TOK * USD_OUT)
    return dict(answered=answered, accounted=answered, parts=len(parts),
                searches=searches, dups=dups, usd=usd,
                minutes=steps * STEP_S / 60)

def planned(parts, rng, empty_rounds=2, budget=5, job_cap=60,
            per_round=4):
    have = [0] * len(parts)
    open_ = set(range(len(parts)))
    empty = [0] * len(parts)
    searches = rounds = calls = 0
    gaps = 0
    while open_ and searches < job_cap:
        rounds += 1
        for i in sorted(open_):
            new = 0
            for _ in range(per_round):    # queries per round
                searches += 1
                calls += 1                # one extract call per hit
                if rng.random() < parts[i]["q"]:
                    new += 1
            have[i] += new
            empty[i] = 0 if new else empty[i] + 1
            if have[i] >= parts[i]["need"]:
                open_.discard(i)
            elif empty[i] >= empty_rounds or rounds >= budget:
                open_.discard(i)
                gaps += 1
    gaps += len(open_)
    answered = sum(h >= p["need"] for h, p in zip(have, parts))
    calls += 2                            # planner and writer
    tokens = calls * 4_000                # [A] ledger summary prompt
    usd = (searches * SEARCH_USD + tokens * USD_IN
           + calls * OUT_TOK * USD_OUT)
    return dict(answered=answered, accounted=answered + gaps,
                parts=len(parts), searches=searches, dups=0, usd=usd,
                minutes=rounds * ROUND_S / 60)

def run(fn):
    qrng, rng = random.Random(191), random.Random(7)
    qs = [question(qrng) for _ in range(120)]   # same 120 for all
    rows = [fn(q, rng) for q in qs]
    parts = sum(r["parts"] for r in rows)
    usd = sorted(r["usd"] for r in rows)
    mins = sorted(r["minutes"] for r in rows)
    s = sum(r["searches"] for r in rows)
    return (100 * sum(r["answered"] for r in rows) / parts,
            100 * sum(r["accounted"] for r in rows) / parts,
            s / 120, 100 * sum(r["dups"] for r in rows) / max(s, 1),
            sum(usd) / 120, mins[113])

if __name__ == "__main__":
    print(f"{'design':26s} {'answered':>8s} {'accounted':>9s} "
          f"{'searches':>8s} {'dup %':>6s} {"$ mean":>6s} {'p95 min':>7s}")
    designs = [(f"loop, cap {c}", lambda p, r, c=c: loop(p, c, r))
               for c in (100, 200, 400)]
    designs.append(("plan + ledger + stop rules", planned))
    for name, fn in designs:
        a, acc, s, d, u, m = run(fn)
        print(f"{name:26s} {a:7.1f}% {acc:8.1f}% {s:8.1f} {d:5.1f}%"
              f" {u:6.2f} {m:7.1f}")
    print("\nsensitivity: planned design by empty rounds before stop")
    for k in (1, 2, 3):
        a, acc, s, d, u, m = run(
            lambda p, r, k=k: planned(p, r, empty_rounds=k))
        print(f"  stop after {k} empty round(s): answered "
              f"{a:.1f}%, searches {s:.1f}, $ {u:.2f}, p95 {m:.1f} min")
