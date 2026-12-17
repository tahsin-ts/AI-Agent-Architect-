# Q3: check an answer against the semantic layer before anyone
# sees it. Returns a list of problems; an empty list means it passed.
import re, sqlite3
from guard import DB

METRICS = {        # the semantic layer: one trusted definition each
  "revenue": {"expr": "SUM(amount)", "additive": True,
              "where": "status = 'completed'"},
  "orders": {"expr": "COUNT(*)", "additive": True,
             "where": "status = 'completed'"},
  "active_customers": {"additive": False,
                       "max_sql": "SELECT COUNT(*) FROM customers"},
  "refund_rate": {"additive": False, "range": (0.0, 1.0)},
}
TOLERANCE = 0.005                         # 0.5% for rounding

def control_total(metric, period, db):
    m = METRICS[metric]
    sql = (f"SELECT {m['expr']} FROM orders WHERE {m['where']} "
           "AND order_date BETWEEN ? AND ?")
    return db.execute(sql, period).fetchone()[0]

def grain_hints(sql, db):
    """Rows per order for each joined table keyed by order_id."""
    hints = []
    for t in re.findall(r"\bJOIN\s+(\w+)", sql, re.I):
        cols = [r[1] for r in db.execute(f"PRAGMA table_info({t})")]
        if "order_id" in cols:
            n, k = db.execute(f"SELECT COUNT(*), COUNT(DISTINCT "
                              f"order_id) FROM {t}").fetchone()
            if n > k:
                hints.append(f"{t} has {n / k:.2f} rows per order:"
                             " aggregate it before the join")
    return hints

def validate(cols, rows, contract, sql, db=None):
    db = db or sqlite3.connect(DB)
    metric, col = contract["metric"], contract["column"]
    if not rows:
        return ["no rows returned"]
    if col not in cols:
        return [f"metric column '{col}' missing"]
    j, problems = cols.index(col), []
    if any(v is None for r in rows for i, v in enumerate(r) if i != j):
        problems.append("NULL in a grouping column")
    if metric is None:              # no definition: shape checks only
        return problems
    m, vals = METRICS[metric], [r[j] for r in rows]
    lo, hi = m.get("range", (0, float("inf")))
    if "max_sql" in m:
        hi = db.execute(m["max_sql"]).fetchone()[0]
    if any(v is None or not lo <= v <= hi for v in vals):
        problems.append(f"{metric} outside [{lo}, {hi}]")
    if m["additive"] and not contract.get("subset"):
        got = sum(vals)
        want = control_total(metric, contract["period"], db)
        if abs(got - want) > TOLERANCE * want:
            problems.append(f"{metric} total {got:,.2f} != control "
                            f"{want:,.2f} (x{got / want:.2f})")
            hints = grain_hints(sql, db)
            if hints:
                problems += hints
            elif got > want:
                problems.append(f"{metric} counts {m['where']} only")
            else:
                a, b = contract["period"]
                problems.append(f"rows missing: check period {a}..{b}")
    return problems
