# Scenario 3 numbers: seven AI ideas, budget for two builds.
# [A] assumed, [D] derived from the others, [M] measured in a probe.
from itertools import combinations

BUDGET_WEEKS = 48            # [A] two engineers for six months
WEEK_COST = 4_600            # [A] loaded cost of one engineer-week, USD

# name: value a year USD [A], effort weeks [A], accuracy needed,
# accuracy a one-week probe reached [M], harm if wrong (0-3) [A],
# reversible (a person sees it before it counts) [A]
IDEAS = {
 "email triage":      (310_000, 20, .97, .983, 2, True),
 "quote drafting":    (240_000, 18, .90, .927, 1, True),
 "demand forecast":   (520_000, 40, .80, .61, 1, True),
 "dispute predictor": (45_000, 10, .75, .71, 1, True),
 "tech Q&A chatbot":  (180_000, 22, .99, .88, 3, False),
 "route planning":    (150_000, 8, .00, .00, 1, True),
 "contract review":   (30_000, 16, .98, .74, 3, False),
}
# data readiness audit, 0-3 each: availability, coverage, labels,
# access [A from the audit interviews]
AUDIT = {
 "email triage":      (3, 3, 2, 3),
 "quote drafting":    (3, 2, 2, 3),
 "demand forecast":   (3, 1, 0, 2),   # stockouts hide demand: no labels
 "dispute predictor": (2, 2, 1, 1),
 "tech Q&A chatbot":  (2, 1, 1, 3),   # 62% of datasheets on file
 "route planning":    (3, 3, 3, 3),
 "contract review":   (1, 1, 0, 1),
}
NOT_AI = {"route planning"}   # a routing solver, bought, not built


def feasible(name):
    """Gates, not points: one blocker stops the idea for this year."""
    value, weeks, need, got, harm, rev = IDEAS[name]
    a = AUDIT[name]
    why = []
    if name in NOT_AI:
        why.append("not an AI problem: buy a solver")
    if min(a) == 0:
        why.append("data blocker: " + ["availability", "coverage",
                   "labels", "access"][a.index(0)])
    if got < need:
        why.append(f"probe {got:.0%} < needed {need:.0%}")
    if harm == 3 and not rev:
        why.append("harm 3 with no person in the loop")
    return why


def p_success(name):
    a = AUDIT[name]
    return 0.35 + 0.05 * sum(a)          # [A] 0.35 at 0, 0.95 at 12


def expected(name):
    value, weeks, *_ = IDEAS[name]
    return value * p_success(name) - weeks * WEEK_COST


def additive(name):
    """The first scorecard: points added up, value weighted 50%."""
    value, weeks, need, got, harm, rev = IDEAS[name]
    a = AUDIT[name]
    return (0.5 * value / 520_000 * 10 + 0.2 * sum(a) / 12 * 10 +
            0.15 * (10 - weeks / 4) + 0.15 * (10 - harm * 3))


def table_ideas():
    print("Idea scorecard")
    print(f"{'idea':19s}{'value/yr':>9s}{'weeks':>6s}{'data':>5s}"
          f"{'p(ok)':>6s}{'EV/yr':>10s}{'added':>7s}  gates")
    for n in IDEAS:
        v, w, *_ = IDEAS[n]
        why = feasible(n)
        print(f"{n:19s}{v/1000:>8.0f}k{w:>6d}{sum(AUDIT[n]):>5d}"
              f"{p_success(n):>6.2f}{expected(n)/1000:>9.0f}k"
              f"{additive(n):>7.1f}  {'; '.join(why) or 'pass'}")


def best_pair(rank, allowed):
    best = None
    for pair in combinations(allowed, 2):
        weeks = sum(IDEAS[n][1] for n in pair)
        if weeks <= BUDGET_WEEKS:
            score = sum(rank(n) for n in pair)
            if not best or score > best[0]:
                best = (score, pair, weeks)
    return best


def table_picks():
    print("\nTwo builds within 48 engineer-weeks")
    s, pair, w = best_pair(additive, list(IDEAS))
    print(f"  additive points:  {' + '.join(pair)} ({w} weeks)")
    ok = [n for n in IDEAS if not feasible(n)]
    s, pair, w = best_pair(expected, ok)
    print(f"  gates, then EV:   {' + '.join(pair)} ({w} weeks), "
          f"EV {s/1000:.0f}k a year")
    print(f"  HiPPO pick:       demand forecast + tech Q&A chatbot "
          f"({IDEAS['demand forecast'][1] + IDEAS['tech Q&A chatbot'][1]}"
          " weeks: over budget)")


# Data readiness probe for the forecast: weeks with a stockout hide
# demand, so the sales history under-counts it [A] shares.
SKUS, WEEKS = 48_000, 156
STOCKOUT_SHARE = 0.11        # [A] SKU-weeks with zero stock at a branch
LOST_SALES = 0.6             # [A] share of a stockout week's demand lost


def table_forecast_data():
    print("\nForecast data probe")
    rows = SKUS * WEEKS
    hidden = rows * STOCKOUT_SHARE
    print(f"  SKU-weeks of history       {rows:,.0f}")
    print(f"  weeks with a stockout      {hidden:,.0f} "
          f"({STOCKOUT_SHARE:.0%}), no flag in the data")
    print(f"  demand under-counted there {LOST_SALES:.0%} -> overall "
          f"{STOCKOUT_SHARE*LOST_SALES:.1%} of demand missing")
    print("  fix first: log stock level per SKU-week (6 weeks of IT) [A]")


def table_sensitivity():
    print("\nWhat would change the pick (EV per year, k)")
    for n in ("email triage", "quote drafting", "dispute predictor"):
        v, w, *_ = IDEAS[n]
        lo = v * 0.5 * p_success(n) - w * WEEK_COST
        hi = v * 1.5 * p_success(n) - w * WEEK_COST
        print(f"  {n:19s} value -50%: {lo/1000:6.0f}k   "
              f"+50%: {hi/1000:6.0f}k")


if __name__ == "__main__":
    table_ideas()
    table_picks()
    table_forecast_data()
    table_sensitivity()
