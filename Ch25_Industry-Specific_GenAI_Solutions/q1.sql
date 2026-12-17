-- Q1. Which copilot changes fail? By change type and by scope.
-- Part 1: one row per (type, scope) group, worst first.
WITH grp AS (
  SELECT change_type,
         out_of_scope                  AS oos,
         COUNT(*)                      AS n,
         SUM(outcome <> 'ok')          AS fails,
         SUM(outcome = 'outage')       AS outages
  FROM change
  GROUP BY change_type, out_of_scope
)
SELECT change_type,
       CASE oos WHEN 1 THEN 'out' ELSE 'in' END        AS scope,
       n,
       fails,
       ROUND(100.0 * fails / n, 1)                     AS fail_pct,
       ROUND(100.0 * fails / SUM(fails) OVER (), 1)    AS pct_of_fails,
       outages
FROM grp
ORDER BY fail_pct DESC, change_type;

-- Part 2: in scope against out of scope, with the risk ratio.
SELECT CASE out_of_scope WHEN 1 THEN 'out' ELSE 'in' END AS scope,
       COUNT(*)                                        AS n,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM change), 1)
                                                    AS pct_of_changes,
       SUM(outcome <> 'ok')                            AS fails,
       ROUND(100.0 * AVG(outcome <> 'ok'), 1)          AS fail_pct,
       SUM(outcome = 'outage')                         AS outages
FROM change
GROUP BY out_of_scope;
