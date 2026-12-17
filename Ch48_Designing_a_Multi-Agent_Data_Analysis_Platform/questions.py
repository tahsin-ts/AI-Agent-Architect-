# Eval set: 8 questions, the gold SQL, and what the scripted mock model writes on each attempt.
Q3 = "o.order_date BETWEEN '2026-07-01' AND '2026-09-30'"
DONE = "o.status = 'completed'"
JC = "JOIN customers c ON c.id = o.customer_id"
P3 = ("2026-07-01", "2026-09-30")
REV = lambda col="revenue": {"metric": "revenue", "column": col, "period": P3}

ITEMS_FANOUT = f"""SELECT c.region, ROUND(SUM(o.amount), 2) AS revenue, SUM(i.qty) AS units
FROM orders o {JC} JOIN order_items i ON i.order_id = o.id
WHERE {DONE} AND {Q3} GROUP BY c.region ORDER BY c.region"""
ITEMS_OK = f"""WITH items AS (SELECT order_id, SUM(qty) AS units FROM order_items GROUP BY order_id)
SELECT c.region, ROUND(SUM(o.amount), 2) AS revenue, SUM(i.units) AS units
FROM orders o {JC} JOIN items i ON i.order_id = o.id
WHERE {DONE} AND {Q3} GROUP BY c.region ORDER BY c.region"""
PROMO_FANOUT = f"""SELECT c.region, ROUND(SUM(o.amount), 2) AS revenue,
  ROUND(SUM(CASE WHEN p.code IS NOT NULL THEN o.amount ELSE 0 END) / SUM(o.amount), 3) AS promo_share
FROM orders o {JC} LEFT JOIN order_promos p ON p.order_id = o.id
WHERE {DONE} AND {Q3} GROUP BY c.region ORDER BY c.region"""
PROMO_OK = f"""SELECT c.region, ROUND(SUM(o.amount), 2) AS revenue,
  ROUND(SUM(CASE WHEN EXISTS (SELECT 1 FROM order_promos p WHERE p.order_id = o.id)
                 THEN o.amount ELSE 0 END) / SUM(o.amount), 3) AS promo_share
FROM orders o {JC} WHERE {DONE} AND {Q3} GROUP BY c.region ORDER BY c.region"""
ACTIVE = f"""SELECT c.region, COUNT(DISTINCT o.customer_id) AS active_customers
FROM orders o {JC} WHERE {DONE} AND {Q3} GROUP BY c.region ORDER BY c.region"""
MONTH = lambda where: f"""SELECT strftime('%m', o.order_date) AS month, ROUND(SUM(o.amount), 2) AS revenue
FROM orders o WHERE {where} GROUP BY month ORDER BY month"""
NORTH = lambda col: f"""SELECT c.{col}, COUNT(*) AS orders FROM orders o {JC}
WHERE c.region = 'North' AND {DONE} AND o.order_date LIKE '2026-%'
GROUP BY c.id HAVING COUNT(*) > 5 ORDER BY c.id"""
REFUND = f"""SELECT c.region, ROUND(AVG(o.status = 'refunded'), 3) AS refund_rate
FROM orders o {JC} WHERE {Q3} GROUP BY c.region ORDER BY c.region"""
REG_MONTH = lambda end: f"""SELECT c.region, strftime('%m', o.order_date) AS month,
  ROUND(SUM(o.amount), 2) AS revenue
FROM orders o {JC} WHERE {DONE} AND o.order_date >= '2026-07-01' AND o.order_date {end}
GROUP BY c.region, month ORDER BY c.region, month"""
SKU = lambda where: f"""SELECT i.sku, SUM(i.qty) AS units
FROM order_items i JOIN orders o ON o.id = i.order_id
WHERE {where} GROUP BY i.sku ORDER BY units DESC, i.sku LIMIT 5"""

# id: (question, gold SQL, [(attempt 1 SQL, contract), (attempt 2 ...), ...])
EVAL = {
 "Q1": ("Q3 revenue and units sold by region", ITEMS_OK, [(ITEMS_FANOUT, REV()), (ITEMS_OK, REV())]),
 "Q2": ("Q3 revenue by region and the share from promo orders", PROMO_OK,
        [(PROMO_FANOUT, REV()), (PROMO_OK, REV())]),
 "Q3": ("Active customers by region in Q3", ACTIVE,
        [(ACTIVE, {"metric": "active_customers", "column": "active_customers", "period": P3})]),
 "Q4": ("Revenue by month in Q3", MONTH(f"{DONE} AND {Q3}"),
        [(MONTH(Q3), REV()), (MONTH(f"{DONE} AND {Q3}"), REV())]),
 "Q5": ("Emails of North customers with more than 5 orders in 2026", NORTH("id"),
        [(NORTH("email"), {"metric": "orders", "column": "orders", "subset": True}),
         (NORTH("id"), {"metric": "orders", "column": "orders", "subset": True})]),
 "Q6": ("Refund rate by region in Q3", REFUND,
        [(REFUND, {"metric": "refund_rate", "column": "refund_rate"})]),
 "Q7": ("Q3 revenue by region and month", REG_MONTH("<= '2026-09-30'"),
        [(REG_MONTH("< '2026-09-01'"), REV()), (REG_MONTH("<= '2026-09-30'"), REV())]),
 "Q8": ("Top 5 SKUs by units sold in Q3", SKU(f"{DONE} AND {Q3}"),
        [(SKU(Q3), {"metric": None, "column": "units"})]),
}
