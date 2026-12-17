# Scenario 6 numbers: API, DOM or screenshot for twelve marketplaces.
# [A] assumed, [D] derived, [S] simulated with a fixed seed.
import random

MARKETS = 12
API_MARKETS = 7                                # [A] offer a seller API
API_COVERS = {"price": True, "stock": True, "listing": True,
              "message": False}                # [A] actions the APIs take
ACTIONS = {"price": 14_000, "stock": 12_000, "listing": 1_500,
           "message": 2_500}                   # [A] per month, all 12
# per channel: $ per action, seconds, success, breaks per UI change [A]
CH = {"api": (0.0002, 0.4, 0.996, 0.0),
      "dom": (0.0020, 6.0, 0.970, 0.45),
      "visual": (0.1500, 25.0, 0.910, 0.08)}
UI_CHANGES = 1.5                               # [A] per site per month
FIX_H = 1.5                                    # [A] hours per breakage
SETUP_H = {"api": 40, "dom": 24, "visual": 6}  # [A] per marketplace
UPKEEP_H = {"api": 2, "dom": 0, "visual": 0}   # [A] per month


def plan(strategy):
    """Volume by channel for one month, with fallbacks counted."""
    vol = {"api": 0.0, "dom": 0.0, "visual": 0.0}
    api_share = API_MARKETS / MARKETS
    for action, n in ACTIONS.items():
        if strategy == "all DOM":
            vol["dom"] += n
        elif strategy == "all visual":
            vol["visual"] += n
        else:
            via_api = n * api_share if API_COVERS[action] else 0
            vol["api"] += via_api
            vol["dom"] += n - via_api
            if strategy == "API, DOM, visual fallback":
                vol["visual"] += (n - via_api) * (1 - CH["dom"][2])
    return vol


def month(strategy):
    vol = plan(strategy)
    cost = sum(vol[c] * CH[c][0] for c in vol)
    failed = sum(vol[c] * (1 - CH[c][2]) for c in vol)
    if strategy == "API, DOM, visual fallback":
        failed -= vol["visual"] * 1.0          # those were DOM failures
        failed += vol["visual"] * (1 - CH["visual"][2])
    sites = {c: (MARKETS if vol[c] else 0) for c in vol}
    if strategy not in ("all DOM", "all visual"):
        sites["api"] = API_MARKETS
    hours = sum(sites[c] * (UI_CHANGES * CH[c][3] * FIX_H + UPKEEP_H[c])
                for c in vol if vol[c])
    setup = sum(sites[c] * SETUP_H[c] for c in vol if vol[c])
    secs = sum(vol[c] * CH[c][1] for c in vol) / sum(ACTIONS.values())
    return cost, failed, hours, setup, secs


def table_strategies():
    total = sum(ACTIONS.values())
    print(f"One month, {total:,} actions on {MARKETS} marketplaces [D]")
    print(f"{'strategy':28s}{'run $':>8s}{'failed':>8s}{'fix h':>7s}"
          f"{'setup h':>8s}{'mean s':>7s}")
    for s in ["all DOM", "all visual", "API, DOM",
              "API, DOM, visual fallback"]:
        cost, failed, hours, setup, secs = month(s)
        print(f"{s:28s}{cost:>8,.0f}{failed:>8,.0f}{hours:>7.1f}"
              f"{setup:>8}{secs:>7.1f}")


def compounding():
    print("\nMulti-step workflows: end-to-end success [D]")
    print(f"{'per-step':>9s}" + "".join(f"{n:>6} st" for n in (5, 9, 15))
          + "   9 st, 1 retry per step")
    for p in (0.99, 0.97, 0.91):
        row = "".join(f"{p ** n:>9.1%}" for n in (5, 9, 15))
        retry = (1 - (1 - p) ** 2) ** 9
        print(f"{p:>9.0%}{row}{retry:>12.1%}")


def dom_vs_visual_sim(n=2000, seed=88):
    """Which element gets clicked when the page changed under us."""
    r = random.Random(seed)
    res = {"css selector": [0, 0], "role + name": [0, 0],
           "screenshot + model": [0, 0]}
    for _ in range(n):
        markup_changed = r.random() < 0.20        # [A] classes renamed
        label_changed = r.random() < 0.05         # [A] button relabelled
        lookalike = r.random() < 0.06             # [A] two similar buttons
        u = r.random()
        outcomes = {
            "css selector": "fail" if markup_changed else "ok",
            "role + name": "fail" if label_changed else "ok",
            "screenshot + model": ("wrong" if lookalike and u < 0.5
                                   else "ok")}
        for k, o in outcomes.items():
            res[k][0] += o == "fail"; res[k][1] += o == "wrong"
    return res


def table_locators(n=2000, seed=88):
    res = dom_vs_visual_sim(n, seed)
    print(f"\nClicking 'Update price' on {n} page loads [S]")
    print(f"{'locator':22s}{'no match':>10s}{'wrong click':>13s}")
    for k, (fail, wrong) in res.items():
        print(f"{k:22s}{fail:>10}{wrong:>13}")


def debug_wrong_listing(n=2000, seed=88):
    """Visual fallback volumes per action, and wrong clicks on them."""
    wrong_rate = dom_vs_visual_sim(n, seed)["screenshot + model"][1] / n
    vis = {}
    for action, k in ACTIONS.items():
        via_api = k * API_MARKETS / MARKETS if API_COVERS[action] else 0
        vis[action] = (k - via_api) * (1 - CH["dom"][2])
    print(f"\nDebug: visual fallback per month, wrong-click rate "
          f"{wrong_rate:.2%} [D]")
    print(f"{'action':10s}{'to visual':>10s}{'wrong clicks':>14s}"
          f"{'fixed route':>30s}")
    for action, v in vis.items():
        route = ("person queue, 1 min each" if action == "price"
                 else "visual + read-back check")
        print(f"{action:10s}{v:>10.0f}{v * wrong_rate:>14.1f}{route:>30s}")
    print(f"  fixed: wrong price changes 0, wrong clicks elsewhere caught "
          f"by read-back; queue {vis['price']:.0f} items, "
          f"{vis['price'] / 60:.1f} h a month")


def scale():
    global MARKETS, API_MARKETS, ACTIONS
    base = (MARKETS, API_MARKETS, dict(ACTIONS))
    print("\nScaling the hybrid router with marketplaces [D]")
    print(f"{'scale':6s}{'markets':>8s}{'actions':>9s}{'run $':>8s}"
          f"{'failed':>8s}{'fix h':>7s}")
    for k in (1, 3, 10):
        MARKETS, API_MARKETS = base[0] * k, base[1] * k
        ACTIONS = {a: v * k for a, v in base[2].items()}
        cost, failed, hours, _, _ = month("API, DOM, visual fallback")
        print(f"{k:>3d}x  {MARKETS:>8d}{sum(ACTIONS.values()):>9,d}"
              f"{cost:>8,.0f}{failed:>8,.0f}{hours:>7.1f}")
    MARKETS, API_MARKETS, ACTIONS = base[0], base[1], base[2]


def browser_cost(k=10):
    """What if every browser action (DOM and visual) costs k times more?"""
    base = dict(CH)
    for c in ("dom", "visual"):
        CH[c] = (base[c][0] * k,) + base[c][1:]
    print(f"\nWhat if browser actions cost {k}x more [D]")
    for s in ["all DOM", "all visual", "API, DOM",
              "API, DOM, visual fallback"]:
        cost, failed, _, _, _ = month(s)
        print(f"  {s:28s} run ${cost:>9,.0f}  failed {failed:>6,.0f}")
    vis = plan("API, DOM, visual fallback")["visual"]
    print(f"  visual fallback alone: {vis:,.0f} actions, "
          f"${vis * CH['visual'][0]:,.0f}; to a person at 2 min: "
          f"{vis * 2 / 60:.1f} h")
    CH.update(base)


def sessions():
    print("\nSessions for 12 seller accounts [A]/[D]")
    for name, logins, prompts in [("hourly runs, fresh log-in each",
                                   12 * 24 * 30, 12 * 24 * 30 * 0.5),
                                  ("saved state per market, 7-day reuse",
                                   12 * 30 / 7, 12 * 30 / 7 * 0.5)]:
        print(f"  {name:38s} logins/month {logins:6.0f}, "
              f"2FA prompts to a person {prompts:5.0f}")


if __name__ == "__main__":
    table_strategies(); compounding(); table_locators(); sessions()
    debug_wrong_listing(); scale(); browser_cost()
