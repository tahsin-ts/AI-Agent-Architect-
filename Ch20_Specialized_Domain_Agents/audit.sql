-- Q1 · Which mistakes make the numbers wrong, and how often
-- does a whole draft hold one?  (SQLite, table: claims)

-- Q1a: share of every audit label, in one pass
SELECT COALESCE(error, 'correct')        AS result,
       COUNT(*)                          AS numbers,
       ROUND(100.0 * COUNT(*)
             / SUM(COUNT(*)) OVER (), 2) AS pct_of_all,
       CASE WHEN error IS NOT NULL
            THEN ROUND(100.0 * COUNT(*)
                 / SUM(COUNT(error)) OVER (), 1)
       END                               AS pct_of_wrong,
       SUM(kind = 'usd')                 AS usd,
       SUM(kind = 'pct')                 AS pct
FROM claims
GROUP BY result
ORDER BY result = 'correct', numbers DESC;

-- Q1b: drafts with at least one wrong number, by length
WITH per_draft AS (
  SELECT draft_id,
         COUNT(*)     AS n_numbers,
         COUNT(error) AS n_wrong      -- COUNT skips NULLs
  FROM claims
  GROUP BY draft_id)
SELECT CASE WHEN n_numbers <= 6 THEN '4-6'
            WHEN n_numbers <= 9 THEN '7-9'
            ELSE '10-14' END                  AS numbers_in_draft,
       COUNT(*)                               AS drafts,
       ROUND(100.0 * SUM(n_wrong > 0)
             / COUNT(*), 1)                   AS pct_with_wrong,
       ROUND(AVG(n_wrong), 2)                 AS avg_wrong
FROM per_draft
GROUP BY numbers_in_draft
ORDER BY MIN(n_numbers);
