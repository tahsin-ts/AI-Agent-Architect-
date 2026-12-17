-- Q1: Q3 2026 completed revenue and units by region, each order
-- counted once, next to the query that shipped.
WITH items AS (                  -- items rolled up: one row per order
  SELECT order_id, SUM(qty) AS units
  FROM order_items
  GROUP BY order_id),
fixed AS (
  SELECT c.region,
         ROUND(SUM(o.amount), 2) AS revenue,
         SUM(i.units)            AS units
  FROM orders o
  JOIN customers c ON c.id = o.customer_id
  JOIN items i     ON i.order_id = o.id
  WHERE o.status = 'completed'
    AND o.order_date BETWEEN '2026-07-01' AND '2026-09-30'
  GROUP BY c.region),
shipped AS (                     -- the agent's query: one row per item
  SELECT c.region, ROUND(SUM(o.amount), 2) AS revenue
  FROM orders o
  JOIN customers c   ON c.id = o.customer_id
  JOIN order_items i ON i.order_id = o.id
  WHERE o.status = 'completed'
    AND o.order_date BETWEEN '2026-07-01' AND '2026-09-30'
  GROUP BY c.region)
SELECT f.region, s.revenue AS shipped, f.revenue, f.units,
       ROUND(s.revenue / f.revenue, 2) AS ratio
FROM fixed f JOIN shipped s USING (region)
UNION ALL
SELECT 'TOTAL', ROUND(SUM(s.revenue), 2), ROUND(SUM(f.revenue), 2),
       SUM(f.units), ROUND(SUM(s.revenue) / SUM(f.revenue), 2)
FROM fixed f JOIN shipped s USING (region);
