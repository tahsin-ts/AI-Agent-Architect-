# Q2. One harness for every model: same invoices, same scorer,
# results by field and by invoice type, with an interval.
import math
from collections import defaultdict
from models import MODELS, extract, cost, latency
from score import score, FIELDS
from choose import verified

def wilson(k, n, z=1.96):
    """95% interval for k right out of n."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return mid - half / (1 + z * z / n), mid + half / (1 + z * z / n)

def evaluate(model, docs):
    """One row per invoice: what was right, and what it cost."""
    rows = []
    for d in docs:
        p = extract(model, d)
        sc = score(p, d["gold"])
        rows.append({"id": d["id"], "slice": d["slice"],
                     "fields": sc, "ok": all(sc.values()),
                     "auto": verified(p), "cost": cost(model, d),
                     "lat": latency(model, d)})
    return rows

def summary(model, rows, volume=30_000):
    n = len(rows)
    ok = sum(r["ok"] for r in rows)
    auto = [r for r in rows if r["auto"]]
    by = defaultdict(list)
    for r in rows:
        by[r["slice"]].append(r["ok"])
    lat = sorted(r["lat"] for r in rows)
    return {"model": model, "acc": ok / n, "ci": wilson(ok, n),
            "field": {f: sum(r["fields"][f] for r in rows) / n
                      for f in FIELDS},
            "slices": {s: sum(v) / len(v) for s, v in by.items()},
            "p95": lat[math.ceil(0.95 * n) - 1],
            "month": sum(r["cost"] for r in rows) / n * volume
                     + MODELS[model]["fixed"],
            "auto_rate": len(auto) / n,
            "auto_acc": sum(r["ok"] for r in auto) / max(1, len(auto)),
            "total_acc": sum(r["fields"]["total"] for r in auto)
                         / max(1, len(auto))}
