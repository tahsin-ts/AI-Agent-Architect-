-- Q1. Where do the seconds go? p50 and p95 per stage, the end-to-end total,
--     and each stage's share of all time spent.
WITH timed AS (
   SELECT request_id, stage, seconds FROM stage_log
   UNION ALL
   SELECT request_id, '7 TOTAL', SUM(seconds) FROM stage_log GROUP BY request_id
),
ranked AS (
   SELECT stage, seconds,
          ROW_NUMBER() OVER (PARTITION BY stage ORDER BY seconds) AS rn,
          COUNT(*)     OVER (PARTITION BY stage)                  AS n
   FROM timed
)
SELECT stage,
       ROUND(MAX(CASE WHEN rn = (n * 50 + 99) / 100 THEN seconds END), 2) AS p50_s,
       ROUND(MAX(CASE WHEN rn = (n * 95 + 99) / 100 THEN seconds END), 2) AS p95_s,
       ROUND(100.0 * SUM(seconds) /
             (SELECT SUM(seconds) FROM stage_log), 1)                   AS share_pct
FROM ranked
GROUP BY stage
ORDER BY stage;
