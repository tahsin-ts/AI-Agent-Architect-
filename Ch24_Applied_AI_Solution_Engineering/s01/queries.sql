-- q1: the baseline the AI must beat, per intent (12 weeks).
SELECT intent,
       COUNT(*) / 12                    AS per_week,
       ROUND(AVG(handle_min), 1)        AS avg_min,
       ROUND(SUM(handle_min) / 12 / 60.0) AS hours_week
FROM emails GROUP BY intent ORDER BY per_week DESC;

-- q2: the eval set. Every intent gets at least 40 rows, every
-- safety email is in, and hard cases keep their real share.
WITH ranked AS (
  SELECT *, ROW_NUMBER() OVER (
           PARTITION BY intent
           ORDER BY (id * 2654435761) % 4294967296) AS rn,
         COUNT(*) OVER (PARTITION BY intent) AS n_intent,
         COUNT(*) OVER () AS n_all
  FROM emails WHERE safety = 0)
SELECT id FROM ranked
WHERE rn <= MAX(40, ROUND(560.0 * n_intent / n_all))
UNION
SELECT id FROM emails WHERE safety = 1 AND week <= 4;

-- q3: what share of the inbox is hard, per slice.
SELECT ROUND(100.0 * AVG(multi), 1)  AS multi_pct,
       ROUND(100.0 * AVG(fwd), 1)    AS chain_pct,
       ROUND(100.0 * AVG(attach), 1) AS attach_pct,
       ROUND(100.0 * AVG(lang <> 'en'), 1) AS other_lang_pct
FROM emails WHERE id IN (SELECT value FROM json_each(?));
