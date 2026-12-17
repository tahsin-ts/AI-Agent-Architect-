"""Q3. Turn every claim about one attribute into a verdict:
VERIFIED, SUPERSEDED, CONTESTED or SINGLE-SOURCE."""
from datetime import date
from origins import PRIMARY

TOL = 0.015            # values within 1.5% agree             [D]
SUPERSEDE_DAYS = 90    # newer value wins if every rival older [D]

def same(a, b):
    if isinstance(a, str):
        return a == b
    return abs(a - b) <= TOL * max(abs(a), abs(b))

def value_groups(claims):
    """Merge claims whose values agree within TOL."""
    groups = []
    for c in claims:
        for g in groups:
            if same(g["value"], c["value"]):
                g["claims"].append(c)
                break
        else:
            groups.append({"value": c["value"], "claims": [c]})
    for g in groups:            # show the value most documents give
        vals = [c["value"] for c in g["claims"]]
        g["value"] = max(vals, key=vals.count)
    return groups

def score(g, origin, dtype):
    g["origins"] = sorted({origin[c["doc"]] for c in g["claims"]})
    g["primary"] = any(dtype[c["doc"]] in PRIMARY
                       for c in g["claims"])
    g["newest"] = max(date.fromisoformat(c["as_of"])
                      for c in g["claims"])
    g["score"] = len(g["origins"]) + (1 if g["primary"] else 0)

def verdict(claims, origin, dtype):
    gs = value_groups(claims)
    for g in gs:
        score(g, origin, dtype)
    if len(gs) == 1:                          # everyone agrees
        g = gs[0]
        ok = len(g["origins"]) >= 2 or g["primary"]
        return ("VERIFIED" if ok else "SINGLE-SOURCE"), g, gs
    gs.sort(key=lambda g: g["newest"], reverse=True)
    gap = [(gs[0]["newest"] - g["newest"]).days for g in gs[1:]]
    if min(gap) >= SUPERSEDE_DAYS:            # the facts changed
        return "SUPERSEDED", gs[0], gs
    gs.sort(key=lambda g: g["score"], reverse=True)
    best, second = gs[0], gs[1]
    if (best["score"] >= 2 * second["score"]
            and len(best["origins"]) >= 2):   # clear winner
        return "VERIFIED", best, gs
    return "CONTESTED", best, gs

def naive(claims):
    """The old rule: most documents wins; 3+ documents = verified."""
    gs = sorted(value_groups(claims),
                key=lambda g: len(g["claims"]), reverse=True)
    n = len(gs[0]["claims"])
    return ("VERIFIED" if n >= 3 else "UNVERIFIED"), gs[0]["value"], n

def fmt(v):
    return v if isinstance(v, str) else f"{v:,.0f}"

if __name__ == "__main__":
    from extract import load, extract_claims
    from origins import origins
    docs = load()
    claims = [c for d in docs for c in extract_claims(d)]
    origin = origins(docs)
    dtype = {d["id"]: d["type"] for d in docs}
    print(f"{'claim':15s} {'old rule (docs)':24s} "
          f"{'new verdict (origins)':27s} other values")
    for attr in dict.fromkeys(c["attr"] for c in claims):
        cs = [c for c in claims if c["attr"] == attr]
        nv, nval, n = naive(cs)
        v, g, gs = verdict(cs, origin, dtype)
        other = ", ".join(f"{fmt(x['value'])} ({len(x['origins'])})"
                          for x in gs if x is not g)
        old = f"{nv} {fmt(nval)} ({n})"
        new = f"{v} {fmt(g['value'])} ({len(g['origins'])})"
        print(f"{attr:15s} {old:24s} {new:27s} {other}")
