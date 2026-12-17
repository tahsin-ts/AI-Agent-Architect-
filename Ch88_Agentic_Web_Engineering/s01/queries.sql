-- q1: what the 19 days of request bodies say was asked for
SELECT p.store,
       COUNT(*)                                   AS requests,
       COUNT(DISTINCT p.sku || lower(json_extract(r.body, '$.email')))
                                                  AS people_items
FROM request_log r
JOIN products p ON p.id = json_extract(r.body, '$.productId')
GROUP BY p.store ORDER BY requests DESC LIMIT 5;

-- q2: recover them into the fixed table (one alert per person, item)
INSERT INTO restock_alerts (sku, email, created_at)
SELECT p.sku, lower(trim(json_extract(r.body, '$.email'))), r.at
FROM request_log r
JOIN products p ON p.id = json_extract(r.body, '$.productId')
WHERE r.path = '/api/restock-alerts'
ORDER BY r.at
ON CONFLICT (sku, email) DO NOTHING;

-- q3: who is owed an email now (items back in stock, not yet told)
SELECT a.sku, p.name, COUNT(*) AS waiting
FROM restock_alerts a JOIN products p USING (sku)
WHERE p.stock > 0 AND a.notified_at IS NULL
GROUP BY a.sku ORDER BY waiting DESC LIMIT 5;
