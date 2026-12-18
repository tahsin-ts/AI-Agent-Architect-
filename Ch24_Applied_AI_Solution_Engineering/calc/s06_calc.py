# Scenario 6 numbers: prompt, RAG, fine-tune or agent for finding a
# part among 48,000. [A] assumed, [D] derived, [S] simulated here.
SKUS = 48_000
CHANGED_WEEK = 600           # [A] SKUs added or changed each week
LOOKUPS_DAY = 38 * 240       # [A] 38 branch counters, 240 lookups a day
DAYS = 26                    # trading days a month
NEW_SHARE = 0.05             # [A] lookups for items under 4 weeks old
WAIT_COST = 0.65             # [A] USD per minute a counter waits
WRONG_COST = 1.2             # [A] per wrong top answer: most are caught
                             # at the counter, 1 in 6 is picked ($7)
PRICE_IN, PRICE_OUT = 3.0, 15.0   # [A] USD per million tokens

# name: top-1 on settled items, on new items, seconds, tokens in,
# tokens out, build weeks, fixed USD a month  [A, from the POC table]
OPTIONS = {
 "prompt only": (0.31, 0.05, 1.2, 1_800, 60, 1, 0),
 "RAG":         (0.89, 0.87, 1.6, 2_400, 80, 4, 400),
 "fine-tune":   (0.92, 0.00, 0.4, 300, 20, 7, 1_800 + 3 * 900),
                 # new items: 0 until the next retrain (see below)
 "agent":       (0.94, 0.93, 6.5, 9_000, 600, 6, 400),
}


def month(name, settled=None, new=None):
    s0, n0, sec, tin, tout, weeks, fixed = OPTIONS[name]
    s0 = settled if settled is not None else s0
    n0 = new if new is not None else n0
    q = LOOKUPS_DAY * DAYS
    acc = (1 - NEW_SHARE) * s0 + NEW_SHARE * n0
    model = q * (tin * PRICE_IN + tout * PRICE_OUT) / 1e6
    wait = q * sec / 60 * WAIT_COST
    wrong = q * (1 - acc) * WRONG_COST
    return dict(acc=acc, model=model + fixed, wait=wait, wrong=wrong,
                total=model + fixed + wait + wrong, weeks=weeks, q=q)


def table_options():
    print("One month, 237,120 lookups")
    print(f"{'option':13s}{'top-1':>7s}{'model+fixed':>12s}{'waiting':>9s}"
          f"{'wrong parts':>12s}{'total':>10s}{'weeks':>6s}")
    for n in OPTIONS:                 # fine-tune retrained every 4 weeks
        m = month(n, new=finetune_fresh(4) if n == "fine-tune" else None)
        print(f"{n:13s}{m['acc']:>7.1%}{m['model']:>12,.0f}"
              f"{m['wait']:>9,.0f}{m['wrong']:>12,.0f}{m['total']:>10,.0f}"
              f"{m['weeks']:>6d}")


def finetune_fresh(retrain_weeks):
    """Share of new-item lookups the fine-tune can answer [S]: an item
    is known only after the next retrain."""
    known = 0
    for age in range(4):                       # items under 4 weeks
        for start in range(retrain_weeks):     # when in the cycle
            known += (start + age) >= retrain_weeks
    return known / (4 * retrain_weeks) * 0.92


def table_fresh():
    print("\nFine-tune: new items it knows, by retrain cadence")
    for w, cost in ((1, 4 * 4_500), (2, 2 * 4_500), (4, 4_500)):
        f = finetune_fresh(w)
        m = month("fine-tune", new=f)
        print(f"  retrain every {w} week(s): new-item top-1 {f:.0%}, "
              f"retrain ${cost:,}/mo, total ${m['total'] - 4_500 + cost:,.0f}")


def table_mix():
    print("\nRAG first, agent only when RAG is unsure")
    unsure = 0.22                              # [A] RAG low-confidence share
    r, a = month("RAG"), month("agent")
    acc_unsure_rag, acc_unsure_agent = 0.62, 0.90   # [A] on that slice
    acc = r["acc"] + unsure * (acc_unsure_agent - acc_unsure_rag)
    q = r["q"]
    model = r["model"] + unsure * (a["model"] - 400)
    wait = r["wait"] + unsure * a["wait"]
    wrong = q * (1 - acc) * WRONG_COST
    print(f"  top-1 {acc:.1%}  model+fixed {model:,.0f}  waiting "
          f"{wait:,.0f}  wrong parts {wrong:,.0f}  total "
          f"{model + wait + wrong:,.0f}")


def table_poc():
    print("\nPOC eval set needed to tell RAG (89%) from agent (94%)")
    import math
    for n in (100, 200, 400, 800):
        se = math.sqrt(0.89 * 0.11 / n + 0.94 * 0.06 / n)
        print(f"  {n:>4d} lookups each: gap 5.0 points, 95% band "
              f"+/- {196 * se:.1f} points")


def table_scale():
    print("\nScaling the mix (RAG + agent when unsure)")
    for k in (1, 3, 10):
        r, a = month("RAG"), month("agent")
        model = (r["model"] - 400 + 0.22 * (a["model"] - 400)) * k + 400
        rps = LOOKUPS_DAY * k / (8 * 3600) * 3    # [A] peak = 3x mean
        print(f"  {k:>2d}x: {LOOKUPS_DAY*k:>7,d} lookups/day, model "
              f"${model:,.0f}/mo, peak {rps:.1f} lookups/s")


if __name__ == "__main__":
    table_options()
    table_fresh()
    table_mix()
    table_poc()
    table_scale()
