# Scores a set of stored offers against the ground truth of the web.
from urllib.parse import urlsplit
from search import canonical
from web import GBP_PER_USD


def truth_map(truth):
    t = {}
    for url, v in truth.items():
        if v:
            t[(v["gtin"], urlsplit(url).netloc)] = dict(v, url=url)
    return t


def score(offers, truth, cat):
    """offers: (gtin, site, url, price, currency) rows."""
    tm, out = truth_map(truth), {"stored": len(offers)}
    keys = ("right", "wrong_price", "wrong_product", "wrong_currency")
    out.update({k: 0 for k in keys})
    for gtin, site, url, price, cur in offers:
        t = tm.get((gtin, site))
        if t is None or (url != "api" and canonical(t["url"]) != url):
            out["wrong_product"] += 1
        elif abs(price - t["price"]) > 0.01:
            out["wrong_price"] += 1
        elif cur != t["currency"]:
            out["wrong_currency"] += 1
        else:
            out["right"] += 1
    return out


def usd(price, cur):
    return price / GBP_PER_USD if cur == "GBP" else price


def cheaper_set(offers, cat, as_usd=True):
    ours = {p["gtin"]: p["our_price"] for p in cat}
    return {g for g, s, u, price, cur in offers
            if (usd(price, cur) if as_usd else price) < ours[g]}


def true_cheaper(truth, cat):
    ours = {p["gtin"]: p["our_price"] for p in cat}
    return {v["gtin"] for v in truth.values()
            if v and v["in_stock"] and usd(v["price"], v["currency"])
            < ours[v["gtin"]]}


def lowest(offers, as_usd=True):
    low = {}
    for g, s, u, price, cur in offers:
        v = usd(price, cur) if as_usd else price
        low[g] = min(low.get(g, v), v)
    return low


def true_lowest(truth, reachable=None):
    low = {}
    for url, v in truth.items():
        if v and v["in_stock"] and (reachable is None
                                    or urlsplit(url).netloc in reachable):
            x = usd(v["price"], v["currency"])
            low[v["gtin"]] = min(low.get(v["gtin"], x), x)
    return low


def lowest_errors(pred, true, tol=0.02):
    """Products whose reported lowest is off by more than tol, or
    missing from the report although a cheaper competitor exists."""
    return sum(1 for g, t in true.items()
               if g not in pred or abs(pred[g] - t) > tol * t)
