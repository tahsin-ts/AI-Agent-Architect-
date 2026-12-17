# Q6 (alternative): the model never writes SQL. It picks metrics,
# dimensions and a period; code compiles SQL from the semantic layer,
# so each metric is summed at its own grain and cannot fan out.
from datetime import date
GRAINS = {        # one row per order, or one row per order item
  "order": "orders o JOIN customers c ON c.id = o.customer_id",
  "item": "order_items i JOIN orders o ON o.id = i.order_id "
          "JOIN customers c ON c.id = o.customer_id",
}
DONE, ALL = "o.status = 'completed'", "1 = 1"
MEASURES = {                  # name: (grain, expression, row filter)
  "revenue": ("order", "ROUND(SUM(o.amount), 2)", DONE),
  "orders": ("order", "COUNT(*)", DONE),
  "active_customers": ("order", "COUNT(DISTINCT o.customer_id)",
                       DONE),
  "refund_rate": ("order", "ROUND(AVG(o.status = 'refunded'), 3)",
                  ALL),
  "units": ("item", "SUM(i.qty)", DONE),
}
DIMS = {"region": ("c.region", {"order", "item"}),
        "month": ("strftime('%m', o.order_date)", {"order", "item"}),
        "sku": ("i.sku", {"item"})}       # an item-level dimension

class NotCovered(Exception):
    """The semantic layer cannot express this question."""

def compile_query(metrics, by, period, order=None, limit=None):
    if not metrics or any(m not in MEASURES for m in metrics):
        raise NotCovered(f"no definition for {metrics}")
    if any(d not in DIMS for d in by):
        raise NotCovered(f"no dimension {by}")
    for d in period:              # dates only: no SQL in a period
        date.fromisoformat(d)
    groups = {}                   # (grain, filter) -> its metrics
    for m in metrics:
        grain, _, flt = MEASURES[m]
        groups.setdefault((grain, flt), []).append(m)
    parts = []
    for (grain, flt), ms in groups.items():
        bad = [d for d in by if grain not in DIMS[d][1]]
        if bad:                    # revenue by sku would fan out
            raise NotCovered(f"{ms[0]} cannot be split by {bad[0]}")
        cols = [f"{DIMS[d][0]} AS {d}" for d in by]
        cols += [f"{MEASURES[m][1]} AS {m}" for m in ms]
        q = (f"SELECT {', '.join(cols)} FROM {GRAINS[grain]} "
             f"WHERE {flt} AND o.order_date BETWEEN "
             f"'{period[0]}' AND '{period[1]}'")
        parts.append(q + (f" GROUP BY {', '.join(by)}" if by else ""))
    sql = f"SELECT {', '.join(by + metrics)} FROM ({parts[0]}) t0"
    for i, part in enumerate(parts[1:], 1):     # join on the dims
        on = f"USING ({', '.join(by)})" if by else "ON 1 = 1"
        sql += f" JOIN ({part}) t{i} {on}"
    sql += f" ORDER BY {order or ', '.join(by) or metrics[0]}"
    return sql + (f" LIMIT {int(limit)}" if limit else "")
