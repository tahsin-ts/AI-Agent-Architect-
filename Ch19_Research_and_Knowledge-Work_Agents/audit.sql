-- Q1. How often is VERIFIED wrong? Table audit has one row per
-- checked claim: brief_id, claim_id, kind, n_docs, n_origins, correct.

-- 1. Claims the old rule called VERIFIED (3+ documents), by origins
SELECT CASE WHEN n_origins = 1 THEN '1 origin'
            ELSE '2+ origins' END             AS independence,
       COUNT(*)                               AS verified,
       ROUND(AVG(n_docs), 1)                  AS avg_docs,
       SUM(1 - correct)                       AS wrong,
       ROUND(100.0 * SUM(1 - correct) / COUNT(*), 1) AS wrong_pct
FROM audit
WHERE n_docs >= 3
GROUP BY independence
UNION ALL
SELECT 'all', COUNT(*), ROUND(AVG(n_docs), 1), SUM(1 - correct),
       ROUND(100.0 * SUM(1 - correct) / COUNT(*), 1)
FROM audit WHERE n_docs >= 3;

-- 2. Three rules side by side: verified, wrong, right ones left out
WITH rules(rule, min_docs, min_origins) AS (
  VALUES ('3+ documents (today)', 3, 1),
         ('5+ documents',         5, 1),
         ('2+ origins',           1, 2)),
judged AS (
  SELECT r.rule, a.correct,
         a.n_docs >= r.min_docs AND a.n_origins >= r.min_origins AS ok
  FROM rules r CROSS JOIN audit a)
SELECT rule,
       SUM(ok)                                    AS verified,
       SUM(ok AND correct = 0)                    AS wrong,
       ROUND(100.0 * SUM(ok AND correct = 0) / SUM(ok), 1) AS wrong_pct,
       SUM(NOT ok AND correct = 1)                AS right_left_out
FROM judged
GROUP BY rule
ORDER BY wrong_pct DESC;
