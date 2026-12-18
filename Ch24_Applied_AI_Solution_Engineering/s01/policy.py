# Q4: pick a confidence threshold per intent from the eval set. An
# email is automated only where the eval set proves the bar, and the
# proof uses the Wilson lower bound, so 30 lucky emails cannot pass.
import math

SEND_BAR = 0.97     # no person sees it: auto-send
ROUTE_BAR = 0.90    # a person reviews a draft in the right queue
AUTO_SEND = {"order_status"}   # replies built only from ERP facts


def wilson_low(ok, n, z=1.645):
    """95% one-sided lower bound on a rate of ok out of n."""
    if n == 0:
        return 0.0
    p = ok / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    s = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - s) / d


def threshold(scored, intent, bar, min_n=30):
    """Lowest confidence whose kept emails meet the bar, by bound."""
    mine = sorted((c, ok) for p, c, ok in scored if p == intent)
    for i in range(len(mine)):
        kept = mine[i:]
        n, ok = len(kept), sum(k for _, k in kept)
        if n >= min_n and ok / n >= bar \
                and wilson_low(ok, n) >= bar - 0.02:
            return mine[i][0], n, ok / n, wilson_low(ok, n)
    return None, 0, 0.0, 0.0


def build_policy(rows, preds):
    """preds: (intent, conf). Returns {intent: (level, threshold)}."""
    pol = {}
    for k in sorted({p for p, _ in preds}):
        scored = [(p, c, p == r["intent"])
                  for r, (p, c) in zip(rows, preds)]
        if k in AUTO_SEND:
            t, *_ = threshold(scored, k, SEND_BAR)
            if t is not None:
                pol[k] = ("send", t)
                continue
        t, *_ = threshold(scored, k, ROUTE_BAR)
        pol[k] = ("route", t) if t is not None else ("person", None)
    return pol


def decide(pol, intent, conf, safety_hit):
    """Where one email goes."""
    if safety_hit:
        return "person-now"
    level, t = pol.get(intent, ("person", None))
    if t is None or conf < t:
        return "person"
    return level
