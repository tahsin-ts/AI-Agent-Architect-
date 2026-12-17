-- Products where an in-stock competitor is cheaper than us, in USD,
-- with the median competitor price from a window function.
WITH usd AS (
  SELECT o.gtin, o.site, o.price * f.usd_per_unit AS usd
  FROM offers o JOIN fx f USING (currency)
  WHERE o.in_stock = 1 AND o.confidence >= 0.8
),
ranked AS (
  SELECT gtin, usd,
         ROW_NUMBER() OVER (PARTITION BY gtin ORDER BY usd) AS rn,
         COUNT(*)     OVER (PARTITION BY gtin)              AS n
  FROM usd
),
median AS (
  SELECT gtin, AVG(usd) AS median_usd, MAX(n) AS sellers
  FROM ranked
  WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
  GROUP BY gtin
)
SELECT p.name, p.our_price, MIN(u.usd) AS lowest_usd,
       m.median_usd, m.sellers
FROM products p
JOIN usd u    ON u.gtin = p.gtin
JOIN median m ON m.gtin = p.gtin
GROUP BY p.gtin
HAVING MIN(u.usd) < p.our_price
ORDER BY p.our_price - MIN(u.usd) DESC;
