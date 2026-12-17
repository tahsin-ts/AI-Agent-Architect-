-- Q1: what the dashboard said, and what was kept
SELECT design,
  ROUND(100.0 * AVG(claim IN ('GREEN','SOLVED')), 1)
    AS dashboard_pct,
  ROUND(100.0 * AVG(claim IN ('GREEN','SOLVED')
                    AND hidden), 1) AS kept_pct,
  SUM(claim IN ('GREEN','SOLVED') AND NOT hidden)
    AS false_green,
  SUM(claim LIKE 'STOPPED%') AS stopped
FROM run GROUP BY design ORDER BY kept_pct;

-- Q2: where today's false greens came from
SELECT kind, COUNT(*) AS false_green
FROM run
WHERE design = 'today' AND claim = 'GREEN' AND NOT hidden
GROUP BY kind ORDER BY false_green DESC;

-- Q3: why the production Fixer blocked patches
SELECT reason, COUNT(*) AS n
FROM block WHERE design = 'production'
GROUP BY reason ORDER BY n DESC;

-- Q4: cost per kept fix ($0.04 a model call [A])
SELECT design, SUM(calls) AS calls,
  SUM(claim IN ('GREEN','SOLVED') AND hidden) AS kept,
  ROUND(0.04 * SUM(calls) * 1.0 /
        SUM(claim IN ('GREEN','SOLVED') AND hidden), 3)
    AS usd_per_kept,
  SUM(prs) AS prs_opened
FROM run GROUP BY design ORDER BY usd_per_kept;
