-- name: per_feature
-- Requests, success rate and spend per feature for the hour.
SELECT feature,
       COUNT(*)                                    AS requests,
       ROUND(AVG(outcome = 'ok') * 100, 1)         AS ok_pct,
       SUM(outcome = 'queued')                     AS queued,
       ROUND(SUM(cost_usd), 4)                     AS cost_usd
FROM gateway_calls
GROUP BY feature
ORDER BY cost_usd DESC;

-- name: fallback_by_5min
-- Who answered, in 5-minute buckets: the outage shows as Corvid's
-- share jumping from 0 to nearly 100 percent.
SELECT CAST(ts / 300 AS INTEGER) * 5               AS minute,
       SUM(provider = 'nimbus')                    AS nimbus,
       SUM(provider = 'corvid')                    AS corvid,
       ROUND(100.0 * SUM(provider = 'corvid')
             / NULLIF(SUM(outcome = 'ok'), 0), 1)  AS corvid_pct
FROM gateway_calls
GROUP BY minute
ORDER BY minute;

-- name: top_tenants
-- The tenants that cost most, with their quota rejections.
SELECT tenant,
       COUNT(*)                                    AS requests,
       SUM(outcome = 'quota')                      AS rejected,
       ROUND(SUM(cost_usd), 4)                     AS cost_usd
FROM gateway_calls
GROUP BY tenant
ORDER BY cost_usd DESC
LIMIT 3;

-- name: p95_latency
-- 95th percentile latency of successful calls per feature.
WITH ranked AS (
  SELECT feature, latency_s,
         ROW_NUMBER() OVER (PARTITION BY feature
                            ORDER BY latency_s)    AS rn,
         COUNT(*)     OVER (PARTITION BY feature)  AS n
  FROM gateway_calls
  WHERE outcome = 'ok'
)
SELECT feature, MIN(latency_s) AS p95_s
FROM ranked
WHERE rn >= 0.95 * n
GROUP BY feature
ORDER BY p95_s DESC;
