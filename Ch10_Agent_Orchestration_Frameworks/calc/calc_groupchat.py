"""Scenario 02 worked numbers: why a group chat that runs long gets
expensive, how often it happens in a week, and what each fix buys.
Every turn makes two model calls (selector + speaker) and both read the
whole transcript unless a window is set. Token counts, prices and the
critic's behaviour are assumptions for the interview [A]; results are
derived [D] or simulated [S]. Run: python3 calc_groupchat.py
"""
import random

SYSTEM, MSG = 600, 350                # tokens [A]
PRICE_IN, PRICE_OUT = 3.00, 15.00     # $ per 1M tokens [A]
SECONDS_PER_CALL = 6.0                # [A]
DAY = 9000                            # planning requests a day [A]
BUDGET = 0.60                         # $ per request [A]


def run(turns, window=None, summary=0):
    tin = tout = 0
    for t in range(turns):
        seen = t if window is None else min(t, window)
        history = seen * MSG + (summary if window is not None
                                and t > window else 0)
        tin += 2 * (SYSTEM + history)          # selector + speaker
        tout += 20 + MSG
    cost = tin / 1e6 * PRICE_IN + tout / 1e6 * PRICE_OUT
    return tin, tout, cost, turns * 2 * SECONDS_PER_CALL / 60


def one_request(rnd, fix):
    """Turns one request takes under each set of rules [S]."""
    impossible = rnd.random() < 0.0003        # critic wants what no tool has
    revise = rnd.random() < 0.25              # one honest revision
    turns = 12 + (2 if revise else 0)         # 3 rounds of 4 agents
    if not impossible:
        if fix in ("today", "A") and rnd.random() < 0.0003:
            # the critic's last line is not exactly "TERMINATE"
            cap = 200 if fix == "today" else 30
            return cap
        return turns
    if fix == "today": return 200
    if fix == "A": return 30
    if fix == "B": return 16                  # turn cap among the caps
    return 12 + 2 * 2                         # C: two revisions, then stop


def week(fix, seed=3):
    rnd = random.Random(seed)
    window = (6, 400) if fix == "C" else (None, 0)
    turns = [one_request(rnd, fix) for _ in range(DAY * 7)]
    costs = {t: run(t, *window)[2] for t in set(turns)}
    tot = sum(costs[t] for t in turns)
    over = sum(1 for t in turns if costs[t] > BUDGET)
    long_ = sum(1 for t in turns if t > 100)
    capped = sum(1 for t in turns if t >= {"today": 200, "A": 30,
                                           "B": 16, "C": 16}[fix]
                 and t > 14)
    turns.sort()
    return dict(cost=tot, over=over, long=long_, capped=capped,
                p99=turns[int(0.99 * len(turns))], top=turns[-1])


def main():
    print("1. One request [D]")
    print(f"   {'run':<44}{'turns':>6}{'tokens in':>12}{'cost':>8}"
          f"{'minutes':>9}")
    for name, args in [("planned: one pass round the 4 agents", (12,)),
                       ("observed: request TR-5512", (200,)),
                       ("fixed: cap 16 + last 6 messages + summary",
                        (16, 6, 400))]:
        tin, tout, cost, mins = run(*args)
        print(f"   {name:<44}{args[0]:>6}{tin:>12,}{cost:>8.2f}"
              f"{mins:>9.1f}")
    a, *_ = run(100); b, *_ = run(200)
    print(f"   doubling the turns from 100 to 200 multiplies input "
          f"tokens by {b / a:.1f}")

    print("\n2. One week, 63,000 requests, four rule sets [S]")
    names = {"today": "today: exact TERMINATE, 200-turn cap",
             "A": "A: lower the cap to 30",
             "B": "B: verdict + turn/token/$/time caps",
             "C": "C: B + transitions, 2 revisions, window"}
    print(f"   {'rules':<42}{'$ a week':>10}{'over $0.60':>11}"
          f"{'>100 turns':>11}{"stopped by a limit":>19}{'p99':>5}{'max':>5}")
    res = {}
    for f in ("today", "A", "B", "C"):
        r = res[f] = week(f)
        print(f"   {names[f]:<42}{r['cost']:>10,.0f}{r['over']:>11,}"
              f"{r['long']:>11}{r["capped"]:>19,}{r['p99']:>5}"
              f"{r['top']:>5}")

    print("\n3. Scaling, $ a month [D]")
    print(f"   {'requests a day':<16}" + "".join(f"{f:>12}" for f in
                                                  ("today", "A", "B", "C")))
    for x in (1, 3, 10):
        print(f"   {DAY * x:<16,}" + "".join(
            f"{res[f]['cost'] * x * 30 / 7:>12,.0f}" for f in
            ("today", "A", "B", "C")))

    print("\n4. Sensitivity: cost of one runaway request [D]")
    print(f"   {'turn cap':<10}{'full transcript':>16}{'window 6 + summary':>20}")
    for cap in (16, 30, 50, 100, 200):
        print(f"   {cap:<10}{run(cap)[2]:>16.2f}"
              f"{run(cap, 6, 400)[2]:>20.2f}")


if __name__ == "__main__":
    main()
