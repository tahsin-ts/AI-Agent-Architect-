-- q1 price for one account: its own price if it has one, else list
SELECT p.sku, p.name, p.status, p.successor,
       COALESCE(a.price, p.list) AS price,
       a.price IS NOT NULL AS account_price
FROM products p
LEFT JOIN account_prices a ON a.sku = p.sku AND a.account = ?
WHERE p.sku = ?;
-- q2 acceptance: lines on the saved quotes that came from the draft
-- unchanged, over every line on those quotes (typed lines included)
SELECT COUNT(*) FILTER (WHERE action = 'kept') * 1.0 /
       NULLIF(COUNT(*), 0)
FROM line_events;
