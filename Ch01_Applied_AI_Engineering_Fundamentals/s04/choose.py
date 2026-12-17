# Q3. Checks that need no gold decide which invoices post by
# themselves; hard rules remove models; the cheapest left wins.
import re
from score import amount, date
from models import MODELS

NEED = dict(region="EU", p95_s=5.0, total_acc=0.995,
            auto_acc=0.97, auto_rate=0.85)

def verified(p, today="2026-12-14"):
    """Post without a person only if the numbers agree with
    each other, the date is real and the number looks right."""
    s, t, tot = (amount(p[k]) for k in ("subtotal", "tax", "total"))
    d = date(p["date"])
    return (None not in (s, t, tot) and s + t == tot
            and (s < 0) == (tot < 0)
            and d is not None and "2025-01-01" <= d <= today
            and re.fullmatch(r"[A-Z]-\d{5}", p["number"])
            is not None)

def passes(s):
    """Reasons a model is out; an empty list means it is in."""
    m, why = MODELS[s["model"]], []
    if m["region"] != NEED["region"]:
        why.append(f"runs in {m['region']}, data must stay in EU")
    if s["p95"] > NEED["p95_s"]:
        why.append(f"p95 {s['p95']:.1f} s > {NEED['p95_s']} s")
    if s["total_acc"] < NEED["total_acc"]:
        why.append(f"auto-posted totals {s['total_acc']:.1%}")
    if s["auto_acc"] < NEED["auto_acc"]:
        why.append(f"auto-posted all fields {s['auto_acc']:.1%}")
    if s["auto_rate"] < NEED["auto_rate"]:
        why.append(f"auto-post rate {s['auto_rate']:.0%}")
    return why

def choose(summaries):
    """Cheapest model with no reasons against it, or None."""
    ok = [s for s in summaries if not passes(s)]
    return min(ok, key=lambda s: s["month"]) if ok else None

def gate(new, old, drop=0.02):
    """Release gate: name every invoice type that got worse
    by more than `drop`. Any name blocks the release."""
    return [f"{k}: {old['slices'][k]:.1%} -> "
            f"{new['slices'][k]:.1%}" for k in old["slices"]
            if old["slices"][k] - new["slices"][k] > drop]
